"""Pin checked, shipped module identities in both binaries. Run for a new base release."""
from pathlib import Path
import sys, json, argparse, hashlib
import refresh_modules as ref

PUBLIC = '4543533120000000753A050083C49447647C4A0F834C7D4CAE73636298D3809F45883226DECA24F927AAF4E23BD2C736942166B0C7DA5CA21711A65F8FEC2DF54490C915BCA71990'
def generate():
    pins=ref.inventory()
    files=ref.package_files(pins)
    baseline=ref.baseline_id(pins)
    shipped={}
    for name in files:
        if name.endswith('.sha256'):
            p=ref.ROOT/name
            recipe,out=p.read_text('ascii').split()
            shipped[p.stem]=(recipe,out)
    if not shipped:raise ValueError("Build a checked module set first")
    # One-time trust anchor: never repin from a user's live auto-update directory.
    py='# Generated release trust roots, no private material.\nPUBLIC=bytes.fromhex('+repr(PUBLIC)+')\n'
    py+=f'BASELINE={baseline!r}\nPINS={pins!r}\nSHIPPED={shipped!r}\n'
    h='/* Embedded trust for the base distribution; other pairs require a signature. */\n'
    h+=f'#define FL_UPDATE_BASE "{baseline}"\n'
    h+='static const unsigned char fl_update_key[]={'+','.join(str(x) for x in bytes.fromhex(PUBLIC))+'};\n'
    h+='static const char *const fl_shipped[]={\n'
    for stem,(recipe,out) in shipped.items():
        h+=f'"{stem} {recipe} {out}",\n'
    h += '};\nstatic const struct {const wchar_t *path, *stem; const char *sha;} fl_independent_pins[]={\n'
    h += ''.join(f'{{L"/{tag}/{path}",L"{Path(path).stem}","{digest}"}},\n' for path,(tag,digest,bases) in pins.items() if not bases)
    return py,h+'};\n'

if __name__=='__main__':
    if sys.argv[1:]==['--pin-release','--from-candidates']:ref.use_checked_candidates(ref.inventory())
    elif sys.argv[1:]!=['--pin-release']:raise SystemExit('Run explicitly with --pin-release from the reviewed build tree')
    py,h=generate()
    (ref.ROOT/'src/automation/module_trust.py').write_text(py,encoding='ascii')
    (ref.ROOT/'src/module_trust.h').write_text(h,encoding='ascii')
