use crate::{ui::View, Radio, Result};
use std::time::{Duration, Instant};
extern "C" {
    fn panel_snapshot();
    fn panel_open() -> i32;
    fn panel_close() -> i32;
    fn panel_draw(rgb: *const u8) -> i32;
    fn panel_event(x: *mut i32, y: *mut i32) -> i32;
}
fn draw(view: &View) -> Result<()> {
    let rgb = view.render();
    if rgb.len() != 240 * 320 * 3 || unsafe { panel_draw(rgb.as_ptr()) } != 0 {
        return Err("display changed".into());
    }
    Ok(())
}
fn interactive(mut view: View) -> Result<()> {
    let start = Instant::now();
    draw(&view)?;
    println!("frame read back");
    unsafe { panel_snapshot() };
    let mut touching = false;
    let mut slide = false;
    while start.elapsed() < Duration::from_secs(30) {
        let (mut x, mut y) = (0, 0);
        let event = unsafe { panel_event(&mut x, &mut y) };
        let cmd = match event {
            0 => continue,
            1 => "next".into(),
            2 => "prev".into(),
            3 => "play".into(),
            4 => "+".into(),
            5 => "-".into(),
            6 => {
                if !touching {
                    println!("touch {x},{y}");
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
        view.input(&cmd)?;
        draw(&view)?;
        println!(
            "event {cmd} station {} volume {}",
            view.radio.tuned, view.volume
        );
    }
    Ok(())
}
pub fn run(radio: Radio) -> Result<()> {
    crate::owner::check_owner(std::path::Path::new("/proc"))?;
    println!("opening panel");
    let result = if unsafe { panel_open() } == 0 {
        interactive(View::new(radio))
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
