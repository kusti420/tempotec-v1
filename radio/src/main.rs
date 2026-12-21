//! Offline V1 radio engine. Decode to a test sink until the hardware path is verified.
use std::{
    env,
    fs::{self, File},
    io::{self, Write},
    path::{Component, Path, PathBuf},
};
use symphonia::core::{
    audio::SampleBuffer, codecs::Decoder, errors::Error, formats::FormatOptions,
    formats::FormatReader, io::MediaSourceStream, probe::Hint,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const STATIONS: [&str; 4] = ["Hardstyle", "Hardcore", "Deutscher Krach", "Mix"];
struct Station {
    name: &'static str,
    songs: Vec<PathBuf>,
    cursor: usize,
}
struct Radio {
    channels: Vec<Station>,
    tuned: usize,
}
enum Event {
    Next,
    Previous,
    End,
}
impl Radio {
    fn load(root: &Path) -> Result<Self> {
        let mut channels = Vec::new();
        for name in STATIONS {
            let path = root.join(format!("{name}.m3u"));
            if !path.try_exists()? {
                continue;
            }
            let mut songs = Vec::new();
            for line in fs::read_to_string(path)?
                .trim_start_matches('\u{feff}')
                .lines()
            {
                if line.is_empty() || line.starts_with('#') {
                    continue;
                }
                let path = Path::new(line);
                if path
                    .components()
                    .any(|c| !matches!(c, Component::Normal(_)))
                    || path.parent() != Some(Path::new(name))
                {
                    return Err(format!("invalid playlist entry {line}").into());
                }
                songs.push(root.join(path));
            }
            if !songs.is_empty() {
                channels.push(Station {
                    name,
                    songs,
                    cursor: 0,
                })
            }
        }
        if channels.is_empty() {
            return Err("no playable stations".into());
        }
        Ok(Self { channels, tuned: 0 })
    }
    fn current(&self) -> &Station {
        &self.channels[self.tuned]
    }
    fn event(&mut self, ev: Event) {
        let n = self.channels.len();
        match ev {
            Event::Next => self.tuned = (self.tuned + 1) % n,
            Event::Previous => self.tuned = (self.tuned + n - 1) % n,
            Event::End => {
                let s = &mut self.channels[self.tuned];
                s.cursor = (s.cursor + 1) % s.songs.len()
            }
        }
    }
}
// A station owns a decoder only once tuned. Switching leaves it at the next packet.
struct Stream {
    format: Box<dyn FormatReader>,
    decoder: Box<dyn Decoder>,
    id: u32,
    samples: Option<SampleBuffer<i16>>,
    frames: u64,
    rejected: u64,
    bytes: Vec<u8>,
}
impl Stream {
    fn open(path: &Path) -> Result<Self> {
        let stream = MediaSourceStream::new(Box::new(File::open(path)?), Default::default());
        let mut hint = Hint::new();
        if let Some(ext) = path.extension().and_then(|s| s.to_str()) {
            hint.with_extension(ext);
        }
        let format = symphonia::default::get_probe()
            .format(
                &hint,
                stream,
                &FormatOptions::default(),
                &Default::default(),
            )?
            .format;
        let track = format.default_track().ok_or("no audio track")?;
        let id = track.id;
        let decoder =
            symphonia::default::get_codecs().make(&track.codec_params, &Default::default())?;

        Ok(Self {
            format,
            decoder,
            id,
            samples: None,
            frames: 0,
            rejected: 0,
            bytes: Vec::new(),
        })
    }
    fn packet(&mut self) -> Result<Option<(u32, usize)>> {
        loop {
            let packet = match self.format.next_packet() {
                Ok(packet) => packet,
                Err(Error::IoError(e))
                    if e.kind() == io::ErrorKind::UnexpectedEof && self.frames > 0 =>
                {
                    return Ok(None)
                }
                Err(e) => return Err(e.into()),
            };
            if packet.track_id() != self.id {
                continue;
            }
            // A malformed frame need not invalidate later packets. The demuxer
            // owns progress. A stream without any good frames still fails at EOF.
            let pcm = match self.decoder.decode(&packet) {
                Ok(pcm) => pcm,
                Err(Error::DecodeError(_)) => {
                    self.rejected += 1;
                    continue;
                }
                Err(e) => return Err(e.into()),
            };
            if pcm.frames() == 0 {
                continue;
            }
            let spec = *pcm.spec();
            let ch = spec.channels.count();
            if self
                .samples
                .as_ref()
                .is_none_or(|buf| buf.capacity() < pcm.frames() * ch)
            {
                self.samples = Some(SampleBuffer::<i16>::new(pcm.capacity() as u64, spec));
            }
            self.frames += pcm.frames() as u64;
            let buf = self.samples.as_mut().unwrap();
            buf.copy_interleaved_ref(pcm);
            self.bytes.clear();
            self.bytes
                .extend(buf.samples().iter().flat_map(|x| x.to_le_bytes()));
            return Ok(Some((spec.rate, ch)));
        }
    }
}
fn decode(path: &Path, sink: &mut dyn Write, first_only: bool) -> Result<u64> {
    let mut stream = Stream::open(path)?;
    let mut first = true;
    while let Some((rate, ch)) = stream.packet()? {
        if first {
            eprintln!("{rate} Hz / {ch} ch / s16le / {} skipped", stream.rejected);
            first = false
        }
        sink.write_all(&stream.bytes)?;
        if first_only {
            break;
        }
    }
    Ok(stream.frames)
}
// Pull one PCM block per request. The consumer controls pacing and can pause
// by stopping requests. No hardware volume or audio route is changed here.
fn serve(mut radio: Radio) -> Result<()> {
    use std::io::Read;
    let mut streams: Vec<Option<Stream>> = radio.channels.iter().map(|_| None).collect();
    let mut out = io::stdout().lock();
    for input in io::stdin().lock().bytes() {
        match input? {
            b'>' => radio.event(Event::Next),
            b'<' => radio.event(Event::Previous),
            b'.' => {}
            b'q' => break,
            _ => return Err("unknown input".into()),
        }
        loop {
            let s = radio.current();
            let slot = &mut streams[radio.tuned];
            if slot.is_none() {
                *slot = Some(Stream::open(&s.songs[s.cursor])?)
            }
            let stream = slot.as_mut().unwrap();
            if let Some((rate, ch)) = stream.packet()? {
                for value in [
                    radio.tuned as u32,
                    s.cursor as u32,
                    rate,
                    ch as u32,
                    stream.bytes.len() as u32,
                ] {
                    out.write_all(&value.to_le_bytes())?
                }
                out.write_all(&stream.bytes)?;
                out.flush()?;
                break;
            }
            *slot = None;
            radio.event(Event::End);
        }
    }
    Ok(())
}
fn main() -> Result<()> {
    let mut args = env::args_os().skip(1);
    let cmd = args
        .next()
        .ok_or("expected probe, pcm, serve or stations")?;
    let path = PathBuf::from(args.next().ok_or("missing path")?);
    if cmd == "serve" {
        return serve(Radio::load(&path)?);
    }
    if cmd == "stations" {
        let mut radio = Radio::load(&path)?;
        for event in std::iter::once(None).chain(args.map(Some)) {
            if let Some(e) = event {
                radio.event(match e.to_str() {
                    Some("next") => Event::Next,
                    Some("prev") => Event::Previous,
                    Some("end") => Event::End,
                    _ => return Err("invalid event".into()),
                });
            }
            let s = radio.current();
            println!("{} {}/{}", s.name, s.cursor + 1, s.songs.len());
            decode(&s.songs[s.cursor], &mut io::sink(), true)?;
        }
    } else if cmd == "pcm" {
        let mut out = io::BufWriter::new(io::stdout().lock());
        let frames = decode(&path, &mut out, false)?;
        out.flush()?;
        eprintln!("{frames} frames");
    } else if cmd == "probe" {
        for file in std::iter::once(path).chain(args.map(PathBuf::from)) {
            println!("{} frames", decode(&file, &mut io::sink(), true)?);
        }
    } else {
        return Err("unknown command".into());
    }
    Ok(())
}
