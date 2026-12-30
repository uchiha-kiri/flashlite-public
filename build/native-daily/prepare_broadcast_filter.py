"""Build optional presentation-only variants from the actual embedded game modules.

The three instruction windows were read from the named AVM2 methods using FFDec
script:pcodehex. Edits preserve byte length, so branch destinations, exception
ranges, traits and the injected FlashLite daily-task ABCs retain their offsets.
"""
import argparse
import hashlib
import lzma
import os
import shutil
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "src"
CHAT = "ChatPlugin"
HUD = "HudPlugin"
ACTIVITY = "OperatingActivityPlugin"
CHAT_PATH = "/NarutoBeta9.37Build300/flash/chat/ChatPlugin.swf"
CHAT_DIGEST = "215124b41b3a6160e5d72c82eac3e32eaac046662ce9ff912dfd77b4d5d6ac2b"
OUT = SRC / "broadcast_filter_data.h"
SCROLL_CLASS = "com.tencent.morefun.naruto.plugin.operatingActivity.activitys.wishingLamp.ScrollText"
SCROLL_METHOD = 'trait method QName(PackageNamespace(""),"addAppendText")'
# Instruction names and resolved operands, independent of ABC constant-pool indexes.
# The sole branch must target the last return; a new callback or side effect needs review.
SCROLL_CODE = """getlocal0
pushscope
getlocal0
getproperty private:m_waitAppendTextList
getlocal1
callpropvoid builtin:push, 1
getlocal0
getproperty private:m_waitAppendTextTypeList
getlocal2
callpropvoid builtin:push, 1
getlocal0
getproperty private:m_waitAppendTextParamsList
getlocal3
callpropvoid builtin:push, 1
getlocal0
getproperty private:m_waitAppendTextList
getproperty public:length
pushbyte 1
ifne finish
findproperty public:visible
pushtrue
initproperty public:visible
getlex com.tencent.morefun.naruto.plugin.ui.util:TimerProvider
getlocal0
getproperty private:updateTextPosition
callpropvoid public:addEnterFrameTask, 1
finish:
returnvoid"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def c_array(header, name):
    match = re.search(r"static const unsigned char " + name + r"\[\]=\{([^}]*)\};", header)
    if not match:
        raise ValueError(f"Missing payload: {name}")
    return bytes.fromhex(match[1].replace(",", " ").replace("0x", ""))


def unpack(data):
    expected = struct.unpack_from("<I", data, 4)[0] - 8
    if data[:3] == b"ZWS":
        properties = data[12]
        lc, rest = properties % 9, properties // 9
        params = dict(id=lzma.FILTER_LZMA1, dict_size=int.from_bytes(data[13:17], "little"),
                      lc=lc, lp=rest % 5, pb=rest // 5)
        body = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[params]).decompress(
            data[17:], max_length=expected + 1)
    elif data[:3] == b"CWS":
        body = zlib.decompress(data[8:])
    elif data[:3] == b"FWS":
        body = data[8:]
    else:
        raise ValueError("Unsupported SWF header")
    if len(body) != expected:
        raise ValueError("Invalid SWF size")
    return body


def activity_window(swf):
    """Resolve exactly ScrollText.addAppendText and verify every opcode before disabling it."""
    from daily_tools import java_bin
    java = str(java_bin() / "java.exe")
    if not java or not shutil.which(java):
        raise ValueError("Java is required. Set FLASHLITE_JAVA to java.exe, set JAVA_HOME, or add Java to PATH.")
    from daily_tools import ffdec_dir
    ffdec = ffdec_dir() / "ffdec.jar"
    with tempfile.TemporaryDirectory(prefix="flashlite-scroll-") as temp:
        work = Path(temp)
        source = work / "module.swf"
        source.write_bytes(swf)
        export = work / "scripts" / (SCROLL_CLASS.replace(".", "/") + ".pcode")
        try:
            subprocess.run([java, "-Djava.awt.headless=true", "-Xmx768m", "-jar", ffdec,
                            "-format", "script:pcodehex", "-selectclass", SCROLL_CLASS,
                            "-export", "script", work, source], check=True, timeout=120,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            text = export.read_text("utf8")
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError("Could not inspect the official ScrollText class with FFDec") from error
    if text.count(SCROLL_METHOD) != 1:
        raise ValueError("ScrollText.addAppendText method missing or ambiguous")
    method = text.split(SCROLL_METHOD)[1].split("end ; method", 1)[0]
    body = re.search(r"^\s*code\s*$(.*?)^\s*end ; code\s*\n\s*end ; body\s*$", method, re.M | re.S)
    if not body or 'returns QName(PackageNamespace(""),"void")' not in method:
        raise ValueError("ScrollText.addAppendText body or return type changed")
    code = body[1]
    hex_lines = re.findall(r"^\s*; ([a-fA-F0-9 ]+)\s*$", code, re.M)
    ops = "\n".join(line.strip() for line in code.splitlines() if line.strip() and not line.strip().startswith(";"))
    ops = re.sub(r'QName\(PrivateNamespace\(null,"\d+"\),"([^"]+)"\)', r'private:\1', ops)
    ops = re.sub(r'QName\(Namespace\("http://adobe.com/AS3/2006/builtin"\),"([^"]+)"\)', r'builtin:\1', ops)
    ops = re.sub(r'QName\(PackageNamespace\("([^"]*)"\),"([^"]+)"\)',
                 lambda m: (m[1] or "public") + ":" + m[2], ops)
    branch = re.search(r"^ifne (ofs[0-9a-f]+)$", ops, re.M)
    if branch:
        ops = ops.replace(branch[1], "finish")
    if ops != SCROLL_CODE or len(hex_lines) != len(SCROLL_CODE.splitlines()) - 1:
        raise ValueError("ScrollText.addAppendText instructions changed; review the new activity module")
    return bytes.fromhex(" ".join(hex_lines))


def make_filtered(module: str, daily_patched: bytes) -> bytes:
    body = unpack(daily_patched)
    if module == HUD:
        # InfoNotifyExecuter.systemNotifyHandler: read locationArr[i], compare to 3,
        # ifne next branch. Pop the read value and jump to the same next branch.
        # The loop still checks other areas of this very same notification.
        before = bytes.fromhex("65 01 6c 0e 65 01 6c 0c 66 fc 0c 24 03 14 99 00 00 "
                               "60 81 09 66 d0 08 66 b0 0d")
        after = before[:11] + bytes.fromhex("29 02 10") + before[14:]
    else:
        if module == CHAT:
            # ChatView.setDanmaku: mDanmaku.showWords(text).
            before = bytes.fromhex("d0 30 d0 66 64 d1 4f c4 01 01 47")
        elif module == ACTIVITY:
            before = activity_window(daily_patched)
        else:
            raise ValueError(f"Unsupported filtered module: {module}")
        # Keep the scope prologue and returnvoid; replace only the intervening
        # work with nop. No inaccessible or out-of-range instructions.
        after = before[:2] + b"\x02" * (len(before) - 3) + before[-1:]
    if len(after) != len(before) or body.count(before) != 1:
        raise ValueError(f"{module}: expected unique instruction window; inspect the new game build")
    return b"CWS" + daily_patched[3:8] + zlib.compress(body.replace(before, after, 1), 9)


def inputs():
    header = (SRC / "native_daily_data.h").read_text("ascii")
    chat = (HERE / "ChatPlugin.swf").read_bytes()
    if sha(chat) != CHAT_DIGEST:
        raise ValueError("Recheck the versioned ChatPlugin")
    yield CHAT, CHAT_PATH, chat
    for name in (HUD, ACTIVITY):
        symbol = "native_daily_" + name
        path = re.search(r'\{L"([^"]+)",' + symbol + r',sizeof', header)
        if not path:
            raise ValueError(f"Missing game-version path for {name}")
        yield name, path[1], c_array(header, symbol)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify current payloads without writing")
    check = parser.parse_args().check
    existing = OUT.read_text("ascii") if check else ""
    lines = ["/* Generated by build/native-daily/prepare_broadcast_filter.py. */"]
    resources = []
    for name, path, data in inputs():
        marker = f"/* {name} source SHA256 {sha(data)} */"
        symbol = "filtered_" + name
        compressed = make_filtered(name, data)
        row = f'{{L"{path}",{symbol},sizeof({symbol})}}'
        resources.append(row)
        if check:
            cached = c_array(existing, symbol)
            if marker not in existing or row not in existing or cached[3:8] != data[3:8] or unpack(cached) != unpack(compressed):
                raise ValueError(f"{name}: stale filtered resource; regenerate before building")
        else:
            lines.extend([marker, f"static const unsigned char {symbol}[]={{"])
            lines.extend(",".join(f"0x{x:02x}" for x in compressed[i:i+24]) + ","
                         for i in range(0, len(compressed), 24))
            lines.append("};")
        print(f"{name}: {'verified' if check else 'generated'}")
    if not check:
        lines.extend(["static const struct {const wchar_t *path;const unsigned char *data;size_t size;} broadcast_filter_resources[]={",
                      ",\n".join(resources), "};"])
        temp = OUT.with_suffix(".tmp")
        temp.write_text("\n".join(lines) + "\n", encoding="ascii")
        temp.replace(OUT)


if __name__ == "__main__":
    main()

