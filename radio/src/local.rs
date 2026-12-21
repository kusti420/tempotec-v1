// HiBy keeps exclusive ownership of the DAC, mixer, display and USB.
use super::{Engine, Radio, Result};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::Path;
use std::time::{Duration, Instant};

const BIND: &str = "127.0.0.1:17831";
const RATE: u32 = 44100;

fn wav(out: &mut impl Write) -> Result<()> {
    out.write_all(b"RIFF\xff\xff\xff\xffWAVEfmt ")?;
    out.write_all(&16u32.to_le_bytes())?;
    out.write_all(b"\x01\0\x02\0")?;
    out.write_all(&RATE.to_le_bytes())?;
    out.write_all(&(RATE * 4).to_le_bytes())?;
    out.write_all(b"\x04\0\x10\0data\xff\xff\xff\xff")?;
    Ok(())
}

fn client(mut socket: TcpStream, engine: &mut Engine, muted: bool) -> Result<()> {
    socket.set_read_timeout(Some(Duration::from_secs(3)))?;
    socket.set_write_timeout(Some(Duration::from_secs(3)))?;
    let mut request = String::new();
    let mut reader = BufReader::new((&socket).take(8192));
    loop {
        if reader.read_line(&mut request)? == 0 {
            return Err("incomplete request".into());
        }
        if request.ends_with("\r\n\r\n") {
            break;
        }
    }
    let mut fields = request.split_whitespace();
    let method = fields.next().unwrap_or("");
    let path = fields.next().unwrap_or("");
    let index = (0..engine.view.radio.channels.len()).find(|i| path == format!("/{i}.wav"));
    let Some(i) = index.filter(|_| matches!(method, "HEAD" | "GET")) else {
        socket.write_all(b"HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\n\r\n")?;
        return Ok(());
    };
    socket.write_all(b"HTTP/1.0 200 OK\r\nContent-Type: audio/wav\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n")?;
    if method == "HEAD" {
        return Ok(());
    }
    engine.view.radio.tuned = i;
    eprintln!("tuned {i}");
    wav(&mut socket)?;
    let start = Instant::now();
    let mut frames = 0u64;
    let mut packet = Vec::new();
    loop {
        packet.clear();
        engine.packet(&mut packet, if muted { 0 } else { 200 })?;
        if packet[8..12] != RATE.to_le_bytes() || packet[12..16] != 2u32.to_le_bytes() {
            return Err("expected 44.1 kHz stereo".into());
        }
        socket.write_all(&packet[20..])?;
        frames += ((packet.len() - 20) / 4) as u64;
        let due = Duration::from_micros(frames * 1000000 / RATE as u64);
        std::thread::sleep(due.saturating_sub(start.elapsed() + Duration::from_millis(250)));
    }
}

pub fn run(root: &Path, muted: bool) -> Result<()> {
    #[cfg(target_arch = "mips")]
    if muted {
        extern "C" {
            fn alarm(seconds: u32) -> u32;
        }
        unsafe {
            alarm(240);
        }
    }
    let radio = Radio::load(&root.join("Music/GABB.EE"))?;
    let listener = TcpListener::bind(BIND)?;
    let mut list = String::new();
    for (i, s) in radio.channels.iter().enumerate() {
        list.push_str(&format!("{},http://{BIND}/{i}.wav\r\n", s.name));
    }
    let path = root.join("radio.txt");
    if path.try_exists()? {
        if std::fs::read(path)? != list.as_bytes() {
            return Err("existing radio.txt preserved".into());
        }
    } else {
        let mut f = std::fs::File::create_new(path)?;
        f.write_all(list.as_bytes())?;
        f.sync_all()?;
    }
    let mut engine = Engine::new(radio);
    println!("ready on {BIND}");
    std::io::stdout().flush()?;
    for socket in listener.incoming() {
        if let Err(e) = client(socket?, &mut engine, muted) {
            eprintln!("{e}")
        }
    }
    Ok(())
}
