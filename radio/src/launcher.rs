use crate::{ui, Radio, Result};
use std::path::Path;
pub struct Launcher {
    path: std::path::PathBuf,
    view: Option<ui::View>,
    missing: bool,
}
impl Launcher {
    pub fn new(path: &Path) -> Self {
        Self {
            path: path.to_owned(),
            view: None,
            missing: false,
        }
    }
    pub fn render(&self) -> Vec<u8> {
        match &self.view {
            Some(v) => v.preview(),
            None => ui::home(self.missing),
        }
    }
    pub fn input(&mut self, cmd: &str) -> Result<bool> {
        let point = cmd
            .split_once(',')
            .and_then(|(x, y)| Some((x.parse::<usize>().ok()?, y.parse::<usize>().ok()?)));
        if let Some(view) = &mut self.view {
            if !view.listing && matches!(point, Some((0..=239, 0..=43))) {
                self.view = None;
            } else {
                view.input(cmd)?;
            }
        } else if cmd == "play" || matches!(point, Some((0..=239, 50..=141))) {
            return Ok(true);
        } else if matches!(point, Some((0..=239, 142..=233))) {
            match Radio::load(&self.path) {
                Ok(radio) => {
                    self.view = Some(ui::View::new(radio));
                    self.missing = false;
                }
                Err(_) => self.missing = true,
            }
        }
        Ok(false)
    }
}
