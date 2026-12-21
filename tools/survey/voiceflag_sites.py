"""List every place SLPS_200.94 reads the voice-on flag (byte 0x1AF2D0) and the branch/call after it."""
import sys
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN
d = open(sys.argv[1] if len(sys.argv) > 1 else "work/disc/SLPS_200.94", "rb").read()
BASE, OFF, END = 0x100000, 0x1000, 0x1AE000
md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 + CS_MODE_LITTLE_ENDIAN)
md.skipdata = True  # R5900-only instructions (lq/sq ...)
code = d[OFF:OFF + (END - BASE)]
ins = list(md.disasm(code, BASE))
for k, i in enumerate(ins):
    if i.mnemonic in ("lbu", "lb") and "-0xd30(" in i.op_str:
        seq = ins[k - 1:k + 7]
        print("; ".join(f"{x.address:x} {x.mnemonic} {x.op_str}" for x in seq))
