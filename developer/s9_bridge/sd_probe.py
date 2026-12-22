"""Validate the SD app container and simulate loading in isolated virtual RAM only.
No RTOS thread is run. Model task creation success and failure with a stub."""
from pathlib import Path
import hashlib,json,struct,sys,subprocess
from unicorn import *
from unicorn.arm_const import *
root=Path(__file__).resolve().parent
prefix='D:/unirtos-toolchain/gcc-arm-none-eabi-10.2.1/bin/arm-none-eabi-'
def sha(data):return hashlib.sha256(data).hexdigest()
def probe(case):
 folder=root/'arm'/case
 meta=json.loads((folder/'result.json').read_text())
 assert meta['link']=='layout' and min(meta['left'])>0 and meta['image_free_after_scratch']>0
 elf=folder/'layout.elf'
 nm=subprocess.check_output([prefix+'nm.exe','-n',str(elf)],text=True)
 sy={r[-1]:int(r[0],16) for line in nm.splitlines() if len(r:=line.split())==3}
 stage=folder/'sd-preview.raw'
 subprocess.run([prefix+'objcopy.exe','-O','binary',str(elf),str(stage)],check=True)
 data=stage.read_bytes()
 start=0x5380000
 assert data[:4]==b'G100' and len(data)==meta['used'][0]==sy['__img_end']-start
 assert sy['g100d_ldr_entry']==start+4 and b'v0.908 Preview' in data
 assert sy['__cache_start']>=start+len(data) and sy['__cache_end']<=sy['g_state']
 assert sy['__far_start']<=sy['gd_worker']<sy['__far_end']
 raw=elf.read_bytes()
 for j in range(struct.unpack_from('<H',raw,44)[0]):
  a=struct.unpack_from('<I',raw,28)[0]+j*struct.unpack_from('<H',raw,42)[0]
  typ,off,va,pa,size,mem=struct.unpack_from('<6I',raw,a)
  if typ==1 and size:
   assert start<=va and data[va-start:va-start+size]==raw[off:off+size]
 results=[]
 for tid in [-1,37]:
  u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
  u.mem_map(0x5340000,0xb0000);u.mem_map(0x20000000,0x20000)
  u.mem_write(0x5340000,b'\x5a'*0xb0000);u.mem_write(start,data)
  u.mem_write(sy['g_state'],bytes(4))
  u.mem_map(0x4ba4000,0x1000)
  u.mem_write(0x4ba4dc8,b'\x70\x47')
  calls=[]
  def ctrl(cpu,a,n,ctx):
   if a==sy['g100d_icache_all_cores']:v=0
   elif a==0x4ba4dc8:
    desc=struct.unpack('<6I',cpu.mem_read(cpu.reg_read(UC_ARM_REG_R0),24))
    assert desc==(2,0,sy['nova_task']|1,150,12288,sy['g_nova_stack']),desc
    calls.append(desc);v=tid
   else:raise ValueError(hex(a))
   cpu.reg_write(UC_ARM_REG_R0,v&0xffffffff)
   cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
  for a in (sy['g100d_icache_all_cores'],0x4ba4dc8):u.hook_add(UC_HOOK_CODE,ctrl,begin=a,end=a)
  u.reg_write(UC_ARM_REG_LR,0x20000001);u.reg_write(UC_ARM_REG_SP,0x2001f000);u.reg_write(UC_ARM_REG_R0,1)
  u.emu_start(start+5,0x20000000,count=600000)
  assert len(calls)==1 and u.reg_read(UC_ARM_REG_PC)==0x20000000 and u.reg_read(UC_ARM_REG_R0)==max(tid,0)
  assert u.mem_read(sy['gd_worker'],4)==bytes(4)
  assert u.mem_read(sy['g_state'],4)==b'NOVA'
  assert u.mem_read(sy['__cache_end']-4,4)==b'ZZZZ'
  results.append(tid)
 report=dict(version='V0.908-fluid-ui',base='c4b6ae4',case=case,sha256=sha(data),elf_sha256=sha(raw),memory=meta,task_creation_stub=results,stock_write_transport=False,device_tested=False)
 print(case,len(data),sha(data),'SD load probe OK')
 return data,report
if __name__=='__main__':
 for case in ['cache12','cache16']:probe(case)
