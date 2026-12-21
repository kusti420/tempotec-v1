// Run the real panel loop with no physical device and no incoming events.
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
pub struct Radio;
mod ui {
    pub struct View;
    impl View {
        pub fn new(_: super::Radio) -> Self {
            Self
        }
        pub fn input(&mut self, _: &str) -> super::Result<()> {
            unreachable!()
        }
        pub fn render(&self) -> Vec<u8> {
            unreachable!()
        }
    }
}
mod launcher {
    pub struct Launcher;
    impl Launcher {
        pub fn new(_: &std::path::Path) -> Self {
            Self
        }
        pub fn input(&mut self, cmd: &str) -> super::Result<bool> {
            assert_eq!(cmd, "120,80");
            Ok(true)
        }
        pub fn render(&self) -> Vec<u8> {
            vec![0; 240 * 320 * 3]
        }
    }
}
mod owner {
    pub fn check_owner(_: &std::path::Path) -> super::Result<()> {
        Ok(())
    }
}
#[allow(dead_code)]
#[path = "src/panel.rs"]
mod panel;
#[no_mangle]
extern "C" fn panel_open() -> i32 {
    0
}
#[no_mangle]
extern "C" fn panel_close() -> i32 {
    0
}
#[no_mangle]
extern "C" fn panel_snapshot() {}
#[no_mangle]
extern "C" fn panel_draw(_: *const u8) -> i32 {
    0
}
#[no_mangle]
extern "C" fn panel_event(x: *mut i32, y: *mut i32) -> i32 {
    match STEP.fetch_add(1, std::sync::atomic::Ordering::SeqCst) {
        0 => {
            unsafe { *x = 120; *y = 80; }
            return 6;
        }
        1 => return 7,
        _ => (),
    }
    std::thread::sleep(std::time::Duration::from_millis(50));
    0
}
static STEP: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
fn main() {
    panel::home(std::path::Path::new("/")).unwrap();
    assert_eq!(STEP.load(std::sync::atomic::Ordering::SeqCst), 2, "handoff before touch release");
    let start = std::time::Instant::now();
    panel::home(std::path::Path::new("/")).unwrap();
    assert!((30..33).contains(&start.elapsed().as_secs()));
    println!("Idle handoff after {:?}", start.elapsed());
}
