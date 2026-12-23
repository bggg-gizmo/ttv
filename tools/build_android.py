"""Build/sign the minimal Java companion with official SDK tools (no Gradle).

--tools contains extracted JDK 17, Android 35 platform and build-tools archives.
--private holds the release signing key and password; never publish it.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def only(root, filename):
    matches = list(root.rglob(filename))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one {filename}, found {len(matches)}")
    return matches[0]


def build(tools, out, private):
    tools, out, private = tools.resolve(), out.resolve(), private.resolve()
    out.mkdir(parents=True, exist_ok=True); private.mkdir(parents=True, exist_ok=True)
    java = only(tools / "jdk", "java.exe")
    javac = java.with_name("javac.exe"); keytool = java.with_name("keytool.exe")
    android = only(tools / "platform", "android.jar")
    aapt = only(tools / "build-tools", "aapt2.exe")
    d8 = only(tools / "build-tools", "d8.jar")
    signer = only(tools / "build-tools", "apksigner.jar")
    align = only(tools / "build-tools", "zipalign.exe")
    env = dict(os.environ, JAVA_HOME=str(java.parent.parent))
    windows = Path(os.environ.get("SystemRoot", "C:/Windows"))
    env["PATH"] = os.pathsep.join((str(java.parent), str(aapt.parent), str(windows/"System32"), str(windows)))
    def run(*command):
        result = subprocess.run([str(item) for item in command], env=env, text=True, capture_output=True, timeout=180,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode:
            raise RuntimeError(Path(command[0]).name+": "+result.stdout+result.stderr)
        return result.stdout+result.stderr
    generated = out / "generated"; generated.mkdir(exist_ok=True)
    classes = out / "classes"; classes.mkdir(exist_ok=True)
    dex = out / "dex"; dex.mkdir(exist_ok=True)
    run(aapt, "compile", "--dir", ROOT/"android/res", "-o", out/"resources.zip")
    run(aapt, "link", "-o", out/"unsigned.apk", "--manifest", ROOT/"android/AndroidManifest.xml", "-I", android,
        "--min-sdk-version", "26", "--target-sdk-version", "35", "--java", generated, out/"resources.zip")
    sources = [*sorted((ROOT/"android/src").rglob("*.java")), *sorted(generated.rglob("*.java"))]
    run(javac, "-encoding", "UTF-8", "--release", "8", "-classpath", android, "-d", classes, *sources)
    run(java, "-cp", d8, "com.android.tools.r8.D8", "--lib", android, "--min-api", "26", "--output", dex, *sorted(classes.rglob("*.class")))
    with zipfile.ZipFile(out/"unsigned.apk", "a") as archive:
        for path in dex.glob("*.dex"):
            archive.write(path, path.name)
    run(align, "-f", "4", out/"unsigned.apk", out/"aligned.apk")
    password = private / "password.txt"; keystore = private / "TTV-companion.p12"
    if not password.exists():
        password.write_text(secrets.token_urlsafe(32))
    if not keystore.exists():
        run(keytool, "-genkeypair", "-keystore", keystore, "-storetype", "PKCS12", "-storepass:file", password,
            "-keypass:file", password, "-alias", "ttv-companion", "-keyalg", "RSA", "-keysize", "3072", "-sigalg", "SHA256withRSA",
            "-validity", "10000", "-dname", "CN=TTV Companion", "-noprompt")
    apk = out / "TTV-Companion.apk"
    run(java, "-jar", signer, "sign", "--ks", keystore, "--ks-key-alias", "ttv-companion", "--ks-pass", "file:"+str(password),
        "--out", apk, out/"aligned.apk")
    verification = run(java, "-jar", signer, "verify", "--verbose", "--print-certs", apk)
    manifest = run(aapt, "dump", "badging", apk)
    permissions = [line.strip() for line in manifest.splitlines() if "uses-permission" in line]
    if permissions != ["uses-permission: name='android.permission.INTERNET'"]:
        raise RuntimeError("Unexpected Android permissions: "+str(permissions))
    (out/"apk-verification.json").write_text(json.dumps({"sha256": hashlib.sha256(apk.read_bytes()).hexdigest(),
        "bytes": apk.stat().st_size, "signing_verification": verification, "manifest": manifest,
        "permissions": ["android.permission.INTERNET"], "device_tested": False}, indent=2), encoding="utf-8")
    print("Built and signature-verified", apk, apk.stat().st_size, "bytes; INTERNET is the only permission.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    build(args.tools, args.out, args.private)
