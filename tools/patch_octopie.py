#!/usr/bin/env python3
"""
patch_octopie.py - torna o OctoPie (com.mtvn.octopie, Unity 5.3, 2016) instalavel
e jogavel em Androids modernos (testado no Android 13).

Uso:
    python patch_octopie.py --xapk "OctoPie+-+a+GAME+SHAKERS+App_2.0.0_APKPure.xapk"

Requisitos: Python 3.8+, JDK (java + javac no PATH).
As ferramentas (apktool, uber-apk-signer, r8, android-stub) sao baixadas
automaticamente na pasta tools/ se nao existirem.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

TOOLS = {
    "apktool.jar": "https://github.com/iBotPeaches/Apktool/releases/download/v2.11.1/apktool_2.11.1.jar",
    "uber-apk-signer.jar": "https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar",
    "r8.jar": "https://storage.googleapis.com/r8-releases/raw/8.3.37/r8.jar",
    "android-stub.jar": "https://repo1.maven.org/maven2/com/google/android/android/4.1.1.4/android-4.1.1.4.jar",
}


def run(cmd, cwd=None):
    print("  $", " ".join(str(c) for c in cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit(f"FALHOU: {cmd[0]} (codigo {r.returncode})")


def ensure_tools(tools_dir):
    os.makedirs(tools_dir, exist_ok=True)
    for name, url in TOOLS.items():
        dest = os.path.join(tools_dir, name)
        if not os.path.exists(dest):
            print(f"baixando {name}...")
            urllib.request.urlretrieve(url, dest)


def unzip_xapk(xapk, work):
    print("[1/9] abrindo o .xapk")
    apk = obb = None
    with zipfile.ZipFile(xapk) as z:
        for name in z.namelist():
            if name.endswith(".apk"):
                apk = os.path.join(work, "base.apk")
                with z.open(name) as src, open(apk, "wb") as out:
                    shutil.copyfileobj(src, out)
            elif name.endswith(".obb"):
                obb = os.path.join(work, "main.obb")
                with z.open(name) as src, open(obb, "wb") as out:
                    shutil.copyfileobj(src, out)
    if not apk or not obb:
        sys.exit("o .xapk precisa conter um .apk e um .obb")
    return apk, obb


def decode(apktool, apk, work):
    print("[2/9] decodificando o APK (apktool)")
    decoded = os.path.join(work, "decoded")
    run(["java", "-jar", apktool, "d", "-f", apk, "-o", decoded])
    return decoded


def patch_manifest(decoded):
    print("[3/9] corrigindo o AndroidManifest.xml")
    path = os.path.join(decoded, "AndroidManifest.xml")
    with open(path, encoding="utf-8") as f:
        xml = f.read()

    # remove SDKs mortos: HockeyApp
    xml = re.sub(r'\s*<activity android:name="net\.hockeyapp[^"]*"[^/]*/>', "", xml)
    # remove SDKs mortos: Upsight (services, receiver com filhos, provider, meta-data)
    xml = re.sub(r'\s*<service android:name="com\.upsight[^"]*"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<receiver[^>]*com\.upsight.*?</receiver>', "", xml, flags=re.S)
    xml = re.sub(r'\s*<provider[^>]*com\.upsight[^>]*/>', "", xml)
    xml = re.sub(r'\s*<meta-data android:name="com\.upsight[^"]*"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<meta-data android:name="com\.google\.android\.gms\.version"[^/]*/>', "", xml)

    # permissões desnecessarias (o jogo nao usa mais armazenamento externo, contas, C2D, licenca)
    for perm in ("WRITE_EXTERNAL_STORAGE", "GET_ACCOUNTS"):
        xml = re.sub(rf'\s*<uses-permission android:name="android\.permission\.{perm}"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<uses-permission android:name="com\.google\.android\.c2dm\.permission\.RECEIVE"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<permission android:name="com\.mtvn\.octopie\.permission\.C2D_MESSAGE"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<uses-permission android:name="com\.mtvn\.octopie\.permission\.C2D_MESSAGE"[^/]*/>', "", xml)
    xml = re.sub(r'\s*<uses-permission android:name="com\.android\.vending\.CHECK_LICENSE"[^/]*/>', "", xml)

    # armazenamento interno em vez de externo
    xml = xml.replace(' android:installLocation="preferExternal"', "")

    # tema fullscreen (a barra de status do Android nao e mais escondida pelo Unity 5.3)
    xml = xml.replace('@android:style/Theme.NoTitleBar"', '@android:style/Theme.NoTitleBar.Fullscreen"')

    # flags modernas no <application>
    xml = xml.replace(
        "<application ",
        '<application android:extractNativeLibs="true" android:largeHeap="true" android:usesCleartextTraffic="true" ',
        1,
    )

    # atividade principal precisa de exported explicito
    xml = re.sub(
        r'(<activity[^>]*android:name="com\.mtvn\.octopie\.UnityPlayerNativeActivity")',
        r'\1 android:exported="true"',
        xml,
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


def patch_sdk(decoded):
    print("[4/9] ajustando minSdk/targetSdk (apktool.yml)")
    path = os.path.join(decoded, "apktool.yml")
    with open(path, encoding="utf-8") as f:
        yml = f.read()
    yml = re.sub(r"minSdkVersion:\s*\d+", "minSdkVersion: 21", yml)
    yml = re.sub(r"targetSdkVersion:\s*\d+", "targetSdkVersion: 28", yml)
    with open(path, "w", encoding="utf-8") as f:
        f.write(yml)


def merge_splits(files_in_dir):
    """O OBB guarda sharedassets1.assets em 168 pedacos sequenciais.
    O Unity le como um stream unico; juntos eles formam o arquivo original."""
    groups = {}
    for name in files_in_dir:
        if ".split" in name:
            base, _, idx = name.rpartition(".split")
            groups.setdefault(base, []).append((int(idx), name))
    return groups


def patch_assets(decoded, obb):
    print("[5/9] embutindo o OBB nos assets do APK")
    data_dir = os.path.join(decoded, "assets", "bin", "Data")
    os.makedirs(data_dir, exist_ok=True)
    with zipfile.ZipFile(obb) as z:
        names = [n for n in z.namelist() if n.startswith("assets/")]
        groups = merge_splits([os.path.basename(n) for n in names])
        split_names = {n for _, n in sum(groups.values(), [])}
        written = {}
        for name in names:
            base = os.path.basename(name)
            if base in split_names:
                continue
            rel = os.path.relpath(name, "assets")
            dest = os.path.join(decoded, "assets", rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
            written[base] = dest
        # arquivos fatiados: concatena na ordem numerica
        for base_name, parts in groups.items():
            parts.sort()
            dest = os.path.join(decoded, "assets", "bin", "Data", base_name)
            with open(dest, "wb") as out:
                for _, part in parts:
                    with z.open("assets/bin/Data/" + part) as src:
                        shutil.copyfileobj(src, out)

    # o jogo nao deve mais procurar OBB no armazenamento externo
    settings = os.path.join(data_dir, "settings.xml")
    with open(settings, encoding="utf-8") as f:
        xml = f.read()
    xml = xml.replace('name="useObb">True', 'name="useObb">False')
    with open(settings, "w", encoding="utf-8") as f:
        f.write(xml)


def build_stubs(here, tools, work):
    print("[6/9] compilando stubs (HockeyApp/Upsight/ObbHelper) -> classes2.dex")
    stub_root = os.path.join(here, "stubs")
    sources = []
    for root, _, files in os.walk(stub_root):
        for f in files:
            if f.endswith(".java"):
                sources.append(os.path.join(root, f))
    classes = os.path.join(work, "stub-classes")
    run(
        ["javac", "-source", "8", "-target", "8",
         "-classpath", os.path.join(tools, "android-stub.jar"),
         "-d", classes] + sources
    )
    dexout = os.path.join(work, "dexout")
    os.makedirs(dexout, exist_ok=True)
    class_files = [os.path.join(r, f) for r, _, fs in os.walk(classes) for f in fs if f.endswith(".class")]
    run(
        ["java", "-cp", os.path.join(tools, "r8.jar"), "com.android.tools.r8.D8",
         "--min-api", "21", "--lib", os.path.join(tools, "android-stub.jar"),
         "--output", dexout] + class_files
    )
    return os.path.join(dexout, "classes.dex")


def build(apktool, decoded, work):
    print("[7/9] reconstruindo o APK (apktool b)")
    out = os.path.join(work, "unsigned.apk")
    run(["java", "-jar", apktool, "b", decoded, "-o", out])
    return out


def rewrite_zip(unsigned, classes2, work):
    print("[8/9] gravando assets SEM compressao + classes2.dex")
    dst = os.path.join(work, "patched.apk")
    with zipfile.ZipFile(unsigned) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            ct = info.compress_type
            # o Unity 5.3 nao consegue descomprimir arquivos grandes na inicializacao
            if info.filename.startswith("assets/bin/Data") and ct != zipfile.ZIP_STORED:
                ct = zipfile.ZIP_STORED
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = ct
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)
        with open(classes2, "rb") as f:
            zout.writestr("classes2.dex", f.read(), compress_type=zipfile.ZIP_DEFLATED)
    return dst


def sign(tools, apk, work):
    print("[9/9] assinando (v1+v2+v3)")
    out = os.path.join(work, "signed")
    os.makedirs(out, exist_ok=True)
    run(["java", "-jar", os.path.join(tools, "uber-apk-signer.jar"), "-a", apk, "-o", out, "--overwrite"])
    for f in os.listdir(out):
        if f.endswith(".apk"):
            return os.path.join(out, f)
    sys.exit("assinatura nao produziu APK")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xapk", required=True, help="caminho do .xapk original")
    p.add_argument("--workdir", default="work", help="pasta temporaria (padrao: work)")
    p.add_argument("--tools", default="tools", help="pasta das ferramentas (padrao: tools)")
    p.add_argument("--output", default="OctoPie-Modern-FINAL.apk", help="APK final")
    args = p.parse_args()

    if not os.path.isfile(args.xapk):
        sys.exit(f"nao encontrei {args.xapk}")

    here = os.path.dirname(os.path.abspath(__file__))
    work = os.path.abspath(args.workdir)
    tools = os.path.abspath(args.tools)
    os.makedirs(work, exist_ok=True)
    ensure_tools(tools)

    apk, obb = unzip_xapk(args.xapk, work)
    decoded = decode(os.path.join(tools, "apktool.jar"), apk, work)
    patch_manifest(decoded)
    patch_sdk(decoded)
    patch_assets(decoded, obb)
    classes2 = build_stubs(here, tools, work)
    unsigned = build(os.path.join(tools, "apktool.jar"), decoded, work)
    patched = rewrite_zip(unsigned, classes2, work)
    signed = sign(tools, patched, work)

    shutil.copy(signed, args.output)
    print("\nOK! APK final:", os.path.abspath(args.output))


if __name__ == "__main__":
    main()
