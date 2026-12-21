use crate::{ui::View, Radio, Result};
use std::time::{Duration, Instant};
extern "C" {
    fn panel_snapshot();
    fn alarm(seconds: u32) -> u32;
    fn panel_open() -> i32;
    fn panel_close() -> i32;
    fn panel_draw(rgb: *const u8) -> i32;
    fn panel_event(x: *mut i32, y: *mut i32) -> i32;
}
fn draw(rgb: Vec<u8>) -> Result<()> {
    if rgb.len() != 240 * 320 * 3 || unsafe { panel_draw(rgb.as_ptr()) } != 0 {
        return Err("display changed".into());
    }
    Ok(())
}
fn interactive(mut view: Option<View>, mut home: Option<crate::launcher::Launcher>) -> Result<()> {
    let mut start = Instant::now();
    draw(match &home {
        Some(h) => h.render(),
        None => view.as_ref().unwrap().render(),
    })?;
    println!("frame read back");
    if home.is_none() {
        unsafe { panel_snapshot() };
    }
    let mut touching = false;
    let mut slide = false;
    let mut leaving = false;
    while start.elapsed() < Duration::from_secs(30) {
        let (mut x, mut y) = (0, 0);
        let event = unsafe { panel_event(&mut x, &mut y) };
        // Consume the remainder of the gesture before releasing EVIOCGRAB.
        if leaving {
            match event {
                7 => break,
                0..=6 => continue,
                _ => return Err("input lost during handoff".into()),
            }
        }
        let cmd = match event {
            0 => continue,
            1 => "next".into(),
            2 => "prev".into(),
            3 => "play".into(),
            4 => "+".into(),
            5 => "-".into(),
            6 => {
                if !touching {
                    slide = y >= 276;
                } else if !slide {
                    continue;
                }
                touching = true;
                if !(0..240).contains(&x) || !(0..320).contains(&y) {
                    continue;
                }
                format!("{x},{}", if slide { 300 } else { y })
            }
            7 => {
                touching = false;
                continue;
            }
            _ => return Err("input lost or HiBy reclaimed display".into()),
        };
        if let Some(h) = &mut home {
            if h.input(&cmd)? {
                if touching {
                    leaving = true;
                    continue;
                }
                break;
            }
            draw(h.render())?;
            start = Instant::now();
            unsafe {
                alarm(45);
            }
        } else if let Some(v) = &mut view {
            v.input(&cmd)?;
            draw(v.render())?;
        }
    }
    Ok(())
}
pub fn home(path: &std::path::Path) -> Result<()> {
    // Bound a stalled userspace launcher even if the input loop stops progressing.
    unsafe {
        alarm(45);
    }
    acquire(None, Some(crate::launcher::Launcher::new(path)))
}
pub fn run(radio: Radio) -> Result<()> {
    acquire(Some(View::new(radio)), None)
}
fn acquire(view: Option<View>, home: Option<crate::launcher::Launcher>) -> Result<()> {
    crate::owner::check_owner(std::path::Path::new("/proc"))?;
    println!("opening panel");
    let result = if unsafe { panel_open() } == 0 {
        interactive(view, home)
    } else {
        Err("cannot acquire panel and inputs".into())
    };
    if unsafe { panel_close() } != 0 {
        return Err("restore failed".into());
    }
    result?;
    println!("verified");
    Ok(())
}
