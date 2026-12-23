// SPDX-License-Identifier: Apache-2.0
//! Private Cargo compiler wrappers for a local Elan export.
//! Configure only in the build subprocess. Do not replace the installed compilers.
use std::env;
use std::ffi::OsString;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{exit, Command, Stdio};

const TARGET: &str = "x86_64-pc-windows-gnu";

fn execute(executable: &Path, args: &[OsString], extra: bool) {
    let mut cmd = Command::new(executable);
    cmd.args(args);
    if extra {
        cmd.stdout(Stdio::null());
        if let Some(dir) = env::var_os("LEANASM_ASM_TEMP") {
            cmd.env("TEMP", &dir).env("TMP", &dir).env("TMPDIR", &dir);
        }
    }
    let code = cmd.status().expect("cannot run compiler");
    if !code.success() {
        exit(code.code().unwrap_or(1));
    }
}

fn rustc(mut args: Vec<OsString>) {
    let compiler = PathBuf::from(args.remove(0));
    let target = args.windows(2).any(|p| p[0] == "--target" && p[1] == TARGET)
        || args.iter().any(|arg| arg == "--target=x86_64-pc-windows-gnu");
    let mut link = false;
    let mut asm = Vec::new();
    let mut it = args.iter();
    while let Some(arg) = it.next() {
        let flag = arg.to_string_lossy();
        if arg == "--print" {
            it.next().expect("missing --print argument");
        } else if arg == "--emit" || flag.starts_with("--emit=") {
            let value = if arg == "--emit" {
                it.next().expect("missing --emit argument").to_string_lossy()
            } else {
                std::borrow::Cow::Borrowed(&flag[7..])
            };
            link |= value.split(',').any(|x| x == "link");
        } else if !flag.starts_with("--print=") && !flag.starts_with("-Csave-temps") {
            asm.push(arg.clone());
        }
    }
    if target && link {
        // The LLVM backend clones a module if it emits both formats in one
        // run. Compile the same inputs twice instead. Preserve crate identity,
        // cfg, edition, target, metadata, optimization and dependency paths.
        asm.push("--emit=asm".into());
        execute(&compiler, &asm, true);
    }
    execute(&compiler, &args, false);
}

fn gcc(args: Vec<OsString>) {
    let compiler = PathBuf::from(env::var_os("LEANASM_GCC").expect("LEANASM_GCC"));
    execute(&compiler, &args, false);
    if !args.iter().any(|a| a == "-c") || args.iter().any(|a| a == "-E") {
        return;
    }
    let Some(i) = args.iter().position(|a| a == "-o") else { return };
    let Some(output) = args.get(i + 1).map(PathBuf::from) else { return };
    let Some(src) = args.iter().find(|v| {
        matches!(Path::new(v).extension().and_then(|e| e.to_str()), Some("c" | "cc" | "cpp" | "s" | "S"))
    }) else { return };
    let input = Path::new(src);
    let dir = PathBuf::from(env::var_os("LEANASM_ASM_TEMP").expect("LEANASM_ASM_TEMP"));
    let base = dir.join(format!("c-{}", std::process::id()));
    let mut dest = base.clone();
    for n in 0.. {
        match fs::create_dir(&dest) {
            Ok(()) => break,
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => {
                dest = base.with_extension(n.to_string());
            }
            Err(e) => panic!("stage directory: {e}"),
        }
    }
    let asm = dest.join("module.s");
    if input.extension().unwrap() == "s" {
        fs::copy(input, &asm).expect("copy assembly");
    } else {
        let mut other = Vec::new();
        let mut it = args.iter();
        while let Some(a) = it.next() {
            match a.to_str().unwrap_or_default() {
                "-o" | "-MF" | "-MT" | "-MQ" => { it.next().expect("missing option value"); }
                "-MMD" | "-MD" | "-MP" | "-c" => (),
                _ if a.to_string_lossy().starts_with("-Wp,-M") => (),
                _ => other.push(a.clone()),
            }
        }
        other.push(if input.extension().unwrap() == "S" { "-E" } else { "-S" }.into());
        other.push("-o".into());
        other.push(asm.into_os_string());
        execute(&compiler, &other, true);
    }
    fs::copy(&output, dest.join("direct.o")).expect("save direct COFF");
    let flags: Vec<_> = args.iter().filter_map(|s| s.to_str())
        .filter(|s| s.starts_with("-Wa,")).collect();
    fs::write(dest.join("flags"), flags.join("\n")).expect("assembler flags");
    fs::write(dest.join("source"), input.to_string_lossy().as_bytes()).expect("source label");
}

fn main() {
    let args = env::args_os().skip(1).collect();
    if env::current_exe().unwrap().file_stem().unwrap() == "leanasm-gcc" {
        gcc(args)
    } else {
        rustc(args)
    }
}
