// A process check can reject a conflicting owner. It cannot grant ownership.
// Only an exclusive launcher may start the diagnostic before HiBy.
pub fn check_owner(proc_root: &std::path::Path) -> Result<(), Box<dyn std::error::Error>> {
    for entry in std::fs::read_dir(proc_root)? {
        let entry = entry?;
        if entry.file_name().to_string_lossy().parse::<u32>().is_err() {
            continue;
        }
        let path = entry.path();
        match std::fs::read_link(path.join("exe")) {
            Ok(exe) if exe.file_name() == Some(std::ffi::OsStr::new("hiby_player")) => {
                return Err("HiBy owns the display. Refusing concurrent panel access".into())
            }
            Ok(_) => (),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn conflict() {
        let root = std::env::temp_dir().join(format!("v1-panel-test-{}", std::process::id()));
        assert!(check_owner(&root).is_err());
        std::fs::create_dir(&root).unwrap();
        let pid = root.join("1057");
        std::fs::create_dir(&pid).unwrap();
        assert!(check_owner(&root).is_ok());
        std::os::unix::fs::symlink("/usr/bin/hiby_player", pid.join("exe")).unwrap();
        assert!(check_owner(&root).is_err());
        std::fs::remove_dir_all(&root).unwrap();
    }
}
