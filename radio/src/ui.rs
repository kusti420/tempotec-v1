use crate::{Event, Radio, Result};
use embedded_graphics::{
    mono_font::{
        ascii::{FONT_10X20, FONT_8X13},
        MonoTextStyle,
    },
    pixelcolor::Rgb888,
    prelude::*,
    primitives::{PrimitiveStyle, Rectangle},
    text::{Baseline, Text},
};
use std::io::{self, Write};

const W: usize = 240;
const H: usize = 320;
const GREEN: Rgb888 = Rgb888::new(93, 176, 76);
const CREAM: Rgb888 = Rgb888::new(227, 221, 202);
const DIM: Rgb888 = Rgb888::new(174, 167, 147);
const ORANGE: Rgb888 = Rgb888::new(232, 112, 42);
const RULE: Rgb888 = Rgb888::new(53, 53, 43);

struct Screen(Vec<u8>);
impl OriginDimensions for Screen {
    fn size(&self) -> Size {
        Size::new(W as u32, H as u32)
    }
}
impl DrawTarget for Screen {
    type Color = Rgb888;
    type Error = std::convert::Infallible;
    fn draw_iter<I: IntoIterator<Item = Pixel<Self::Color>>>(
        &mut self,
        pixels: I,
    ) -> std::result::Result<(), Self::Error> {
        for Pixel(Point { x, y }, c) in pixels {
            if (0..W as i32).contains(&x) && (0..H as i32).contains(&y) {
                let idx = (y as usize * W + x as usize) * 3;
                self.0[idx..idx + 3].copy_from_slice(&[c.r(), c.g(), c.b()]);
            }
        }
        Ok(())
    }
}
impl Screen {
    fn text(&mut self, x: i32, y: i32, s: &str, big: bool, c: Rgb888) {
        let font = if big { &FONT_10X20 } else { &FONT_8X13 };
        Text::with_baseline(
            s,
            Point::new(x, y),
            MonoTextStyle::new(font, c),
            Baseline::Top,
        )
        .draw(self)
        .unwrap();
    }
    fn rect(&mut self, x: i32, y: i32, w: u32, h: u32, c: Rgb888) {
        Rectangle::new(Point::new(x, y), Size::new(w, h))
            .into_styled(PrimitiveStyle::with_fill(c))
            .draw(self)
            .unwrap();
    }
}
fn fit(s: &str, n: usize) -> String {
    let mut ascii: String = s
        .chars()
        .map(|c| {
            if c.is_ascii_graphic() || c == ' ' {
                c
            } else {
                '?'
            }
        })
        .collect();
    if ascii.len() > n {
        ascii.truncate(n - 3);
        ascii.push_str("...")
    }
    ascii
}
pub struct View {
    pub(super) radio: Radio,
    pub(super) volume: u16,
    pub(super) paused: bool,
    pub(super) listing: bool,
}
impl View {
    pub fn new(radio: Radio) -> Self {
        Self {
            radio,
            volume: 0,
            paused: true,
            listing: false,
        }
    }
    pub fn input(&mut self, cmd: &str) -> Result<()> {
        match cmd {
            "next" | "hold+" => self.radio.event(Event::Next),
            "prev" | "hold-" => self.radio.event(Event::Previous),
            "end" => self.radio.event(Event::End),
            "play" => self.paused = !self.paused,
            "+" => self.volume = (self.volume + 1).min(200),
            "-" => self.volume = self.volume.saturating_sub(1),
            "list" => self.listing = !self.listing,
            _ => {
                let (x, y) = cmd.split_once(',').ok_or("expected x,y")?;
                let (x, y) = (x.parse::<usize>()?, y.parse::<usize>()?);
                if x >= W || y >= H {
                    return Err("outside panel".into());
                }
                if self.listing {
                    if y < 48 || y >= 272 {
                        self.listing = false
                    } else if (y - 48) / 56 < self.radio.channels.len() {
                        self.radio.tuned = (y - 48) / 56;
                        self.listing = false
                    }
                } else {
                    match y {
                        0..=43 => self.listing = true,
                        144..=199 => self.input(["prev", "play", "next"][x / 80])?,
                        200..=249 => self.input(if x < 52 {
                            "-"
                        } else if x >= 188 {
                            "+"
                        } else {
                            "list"
                        })?,
                        276..=319 => self.volume = ((x * 200 + 119) / 239) as u16,
                        _ => {}
                    }
                }
            }
        }
        Ok(())
    }
    pub fn render(&self) -> Vec<u8> {
        let mut fb = Screen(vec![0; W * H * 3]);
        let s = self.radio.current();
        if self.listing {
            fb.text(12, 13, "< STATIONS", true, ORANGE);
            for (i, c) in self.radio.channels.iter().enumerate() {
                let y = 48 + i as i32 * 56;
                let active = i == self.radio.tuned;
                fb.rect(0, y, 240, 1, RULE);
                if active {
                    fb.rect(0, y + 1, 3, 55, ORANGE)
                }
                fb.text(
                    12,
                    y + 18,
                    c.name,
                    true,
                    if active { ORANGE } else { CREAM },
                );
                fb.text(186, y + 21, &format!("{:>5}", c.songs.len()), false, DIM);
            }
            fb.rect(0, 272, 240, 1, RULE);
            fb.text(12, 287, "Back to radio", false, GREEN);
        } else {
            fb.text(12, 11, "= ABYSS", true, GREEN);
            fb.text(164, 15, "SD RADIO", false, DIM);
            fb.rect(0, 43, 240, 1, RULE);
            fb.text(12, 52, s.name, true, ORANGE);
            let file = s.songs[s.cursor].file_stem().unwrap().to_string_lossy();
            let name = file.rsplit_once(" [").map_or(file.as_ref(), |(n, _)| n);
            let (artist, title) = name.split_once(" - ").unwrap_or(("", name));
            fb.text(12, 80, &fit(title, 21), true, CREAM);
            fb.text(12, 104, &fit(artist, 27), false, DIM);
            fb.text(
                12,
                125,
                if self.paused { "PAUSED" } else { "PLAYING" },
                false,
                GREEN,
            );
            let pos = format!("{} / {}", s.cursor + 1, s.songs.len());
            fb.text(228 - pos.len() as i32 * 8, 125, &pos, false, DIM);
            fb.rect(0, 144, 240, 1, RULE);
            fb.text(30, 162, "|<", true, CREAM);
            fb.text(110, 162, if self.paused { " >" } else { "||" }, true, GREEN);
            fb.text(190, 162, ">|", true, CREAM);
            fb.rect(0, 199, 240, 1, RULE);
            fb.text(21, 215, "-", true, CREAM);
            fb.text(80, 218, "= Stations", false, CREAM);
            fb.text(209, 215, "+", true, CREAM);
            fb.text(12, 256, "VOLUME", false, DIM);
            fb.text(156, 256, &format!("{:>3} / 200", self.volume), false, GREEN);
            let x = i32::from(self.volume) * 228 / 200;
            fb.rect(0, 295, 240, 6, RULE);
            fb.rect(0, 295, x as u32 + 6, 6, GREEN);
            fb.rect(x, 287, 12, 22, GREEN);
        }
        fb.0
    }
}
pub fn snapshot(radio: Radio, args: impl Iterator<Item = std::ffi::OsString>) -> Result<()> {
    let mut view = View::new(radio);
    for arg in args {
        view.input(arg.to_str().ok_or("invalid input")?)?
    }
    let mut out = io::stdout().lock();
    out.write_all(b"P6\n240 320\n255\n")?;
    out.write_all(&view.render())?;
    Ok(())
}

pub fn home(missing: bool) -> Vec<u8> {
    let mut fb = Screen(vec![0; W * H * 3]);
    fb.text(12, 14, "ABYSS", true, GREEN);
    fb.text(164, 18, "V1 / DEV", false, DIM);
    for y in [50, 142, 234] {
        fb.rect(0, y, 240, 1, RULE);
    }
    fb.rect(0, 51, 3, 91, GREEN);
    fb.text(12, 72, "Music player", true, CREAM);
    fb.text(214, 72, ">", true, GREEN);
    fb.text(12, 103, "HiBy playback + settings", false, DIM);
    fb.text(12, 164, "SD Radio", true, CREAM);
    fb.text(214, 164, ">", true, ORANGE);
    fb.text(
        12,
        195,
        if missing {
            "No playlists / Tap to retry"
        } else {
            "Muted control preview"
        },
        false,
        ORANGE,
    );
    fb.text(12, 254, "Play opens HiBy", false, CREAM);
    fb.text(12, 278, "Auto-open after 30s idle", false, DIM);
    fb.0
}
impl View {
    pub fn preview(&self) -> Vec<u8> {
        if self.listing { return self.render(); }
        let mut fb = Screen(self.render());
        fb.rect(0, 0, 240, 43, Rgb888::BLACK);
        fb.text(12, 11, "< HOME", true, GREEN);
        fb.text(188, 15, "MUTED", false, ORANGE);
        fb.0
    }
}
