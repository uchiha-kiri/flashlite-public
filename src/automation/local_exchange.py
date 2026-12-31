"""Local, read-only exchange display recipe. No network, credentials or disk output."""
import hashlib
import lzma
import struct
import zlib

from module_trust import SHIPPED, PINS

PATH = 'flash/core/naruto.exui.swf'
REFERENCE = 'c638b92d3e10a8ced193ca0881edb2ca93d6ba7340c6963d5b955057658aa553.naruto.exui'
LIMIT = 8 << 20
PREFIX = b'com/tencent/morefun/naruto/plugin/exui/'
# Original DoABC records from the audited 11.44 version. Names alone are insufficient.
HOOKS = {
    PREFIX + b'item/ItemIcon': '11caf99a0c361472912db0ea63bc62f360ea1fe7cc3db38f3ac5c8fda1dd696a',
    PREFIX + b'tooltip/CardItemTooltip': '65d46590c4831fff6281a421fa74dfa6c6bddc07c6648a224a1ba187ed315f4c',
    PREFIX + b'tooltip/RewardPackageItemTooltip': '7ef7b0287d488bb05dd9407dad9d9a3429ddddbdb42af4013a76b4eb0ec6ef5e',
    PREFIX + b'tooltip/CommonItemTooltip': '48ad45b406d188009ff6c62bfae8bd7ca306f3cead4c58d17572890f4279672f',
    PREFIX + b'tooltip/BeastFragmentTooltip': '8aec67e5ffe3a81b34f6a0072db9b8e20387df070605925bbd859500cb33abc8',
}
BRIDGE = b'FlashLite'


def require(ok):
    if not ok:
        raise ValueError('不符合本地兑换显示适配条件')


def unpack(data):
    require(18 <= len(data) <= LIMIT and data[1:4] == b'WS\r')
    size = int.from_bytes(data[4:8], 'little') - 8
    require(8 <= size <= LIMIT - 8)
    if data[0] == ord('Z'):
        require(int.from_bytes(data[8:12], 'little') == len(data)-17)
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=32 << 20)
        body = decoder.decompress(data[12:17]+b'\xff'*8+data[17:], max_length=size+1)
        require(decoder.eof and not decoder.unused_data)
    elif data[0] == ord('C'):
        decoder = zlib.decompressobj()
        body = decoder.decompress(data[8:], size+1)
        require(decoder.eof and not decoder.unused_data)
    else:
        require(data[0] == ord('F'))
        body = data[8:]
    require(len(body) == size)
    return body


def records(body):
    pos = (5 + 4*(body[0] >> 3) + 7)//8 + 4
    seen = set()
    for _ in range(32000):
        start = pos
        require(pos+2 <= len(body))
        header = int.from_bytes(body[pos:pos+2], 'little')
        kind, length = divmod(header, 64)
        pos += 2
        if length == 63:
            require(pos+4 <= len(body))
            length = int.from_bytes(body[pos:pos+4], 'little')
            pos += 4
        end = pos+length
        require(end <= len(body) and kind != 72)
        if kind == 82:
            require(length >= 9)
            split = body.find(b'\0', pos+4, min(end, pos+516))
            require(split > pos+4)
            name = body[pos+4:split]
            require(name not in seen)
            seen.add(name)
            yield name, start, end, body[pos:end]
        if kind == 0:
            require(not length and end == len(body))
            return
        pos = end
    raise ValueError('兑换资源标签过多')


def template(folder):
    recipe, expected = SHIPPED[REFERENCE]
    require(recipe == PINS[PATH][2][''])
    with (folder/(REFERENCE+'.swf')).open('rb') as stream:
        data = stream.read(LIMIT+1)
    require(len(data) <= LIMIT and hashlib.sha256(data).hexdigest() == expected)
    body = unpack(data)
    parts = {name: body[start:end] for name,start,end,_ in records(body)
             if name in HOOKS or name == BRIDGE}
    require(len(parts) == len(HOOKS)+1)
    return parts


def adapt(data, folder):
    body = unpack(data)
    require(b'flashlite.exchange' not in body)
    edits = []
    first = None
    for name,start,end,payload in records(body):
        if first is None:
            first = start
        require(name != BRIDGE)
        if name in HOOKS:
            require(hashlib.sha256(payload).hexdigest() == HOOKS[name])
            edits.append((start,end,name))
    require(len(edits) == len(HOOKS))
    parts = template(folder)
    result = bytearray(body[:first])
    result.extend(parts[BRIDGE])
    pos = first
    for start,end,name in edits:
        result.extend(body[pos:start])
        result.extend(parts[name])
        pos = end
    result.extend(body[pos:])
    require(len(result) <= LIMIT-8)
    # A plain SWF avoids a second compression pass. The parent keeps it in RAM only.
    return b'FWS'+data[3:4]+struct.pack('<I', len(result)+8)+result


def run_mapping(handle, folder):
    """One anonymous section inherited from the FlashLite worker. Never accept file paths."""
    import ctypes as ct
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    view = kernel.MapViewOfFile
    view.argtypes = [ct.c_void_p,ct.c_uint32,ct.c_uint32,ct.c_uint32,ct.c_size_t]
    view.restype = ct.c_void_p
    addr = view(handle, 6, 0, 0, LIMIT+8)
    if not addr:
        return 2
    try:
        length, status = struct.unpack('<II', ct.string_at(addr, 8))
        require(18 <= length <= LIMIT and status == 0)
        result = adapt(ct.string_at(addr+8, length), folder)
        ct.memmove(addr+8, result, len(result))
        ct.memmove(addr, struct.pack('<II', len(result), 1), 8)
        return 0
    finally:
        kernel.UnmapViewOfFile(ct.c_void_p(addr))
