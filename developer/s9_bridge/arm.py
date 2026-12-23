from pathlib import Path
import subprocess as sp,os,sys,re,json
here=Path(__file__).resolve().parent
os.chdir(here)
d=here/'arm';d.mkdir(exist_ok=True)
app=here.parent;sim=app/'simulator';up=here.parents[2]/'nova-v100-src/developer/src';pc=here/'sim'
tbin=here.parents[2]/'toolchain/mingw64/bin'
os.environ['PATH']=str(tbin)+os.pathsep+os.environ.get('PATH','')
tool=str(tbin/'arm-none-eabi-')
cc=tool+'gcc.exe'
sys.path.insert(0,str(pc))
from ui_port_sources import generate
(pc/'out').mkdir(exist_ok=True)
generate(up,pc/'out')
def read(p):return p.read_text(encoding='utf8')
def save(p,s):p.write_text(s,encoding='utf8');return p
def make(name):
 slots=32 if name=='standard' else (int(name[5:]) if name.startswith('cache') else 0)
 full=slots or name in ['menu','lean','trim']
 lean=slots or name in ['lean','trim']
 out=d/name;out.mkdir(exist_ok=True)
 def emit(file,s):return save(out/file,s)
 flags=['-mcpu=cortex-a7','-mthumb','-Os','-ffreestanding','-nostdlib','-ffunction-sections','-fdata-sections','-fno-builtin','-fno-exceptions','-DCUBE_HOST','-fstack-usage']
 if not full:flags+=['-DNOVA_NO_S9']
 for folder in [out,here,app/'src',pc,pc/'out',sim,sim/'out',up]:flags+=['-I',str(folder)]
 def run(args):
  r=sp.run([cc,*args],text=True,capture_output=True)
  if r.returncode:sys.exit(f"CMD: {' '.join(args[-3:])}\n{r.stderr}")
  return r.stdout
 srcs=[app/'src/entry.S',pc/'out/gfx_g100d_generated.c',pc/'out/ui_g100d_generated.c',pc/'menu_g100d_port.c',pc/'out/can_g100d_generated.c',up/'filmdb.c',up/'looks.c',pc/'out/assets.c',up/'lutc.c',up/'lut3d.c',up/'cube.c',pc/'feat_g100d.c',pc/'pages_g100d.c',sim/'i18n_g100d.c',app/'src/plat_g100d.c']
 if name!='base':
  lang=read(sim/'i18n_g100d.c')
  lang=lang[:lang.index('extern const font')]+'const glyph *i18n_glyph(const font*f,unsigned cp,const u8**blob){return 0;}\n'+lang[lang.index('int i18n_wanted'):]
  if full:lang=lang.replace('#include "zh_i18n_data.h"','#include "'+(pc/'zh_i18n_data.h').as_posix()+'"')
  srcs[13]=emit('i18n_g100d.c',lang)
 if full:
  emit('preview_version.h',read(pc/'preview_version.h'))
  from task_port import port
  srcs[14]=emit('plat_g100d.c',port(read(srcs[14])))
  srcs[12]=pc/'pages_g100d.c'
  assets=read(pc/'out/assets.c')
  if lean:
   gfx=read(pc/'out/gfx_g100d_generated.c').replace('static int text16(','extern int s9_is_open(void);\n'+read(here/'measure_text.inc')+'\nstatic int text16(')
   gfx=gfx.replace('    int pen = x * 16, prev = -1, any','    if(f->n>64 && s9_is_open())return arm_txt(x,ytop+f->height/10,s,c,f->height*4/5,256,draw);\n    int pen = x * 16, prev = -1, any')
   gfx=gfx.replace('else { const glyph *eg = i18n_glyph(f, cp, &blob); if (!eg) { gi = qmark(f); blob = asset_blob; } else { g = eg; goto have; } }',
    'else { const glyph *eg = i18n_glyph(f, cp, &blob); if (!eg) { if (cp >= 0x100 && gd_font_service) { if (!draw && ((cp >= 0x3000u && cp < 0xa000u) || (cp >= 0xff01u && cp <= 0xff60u))) { int px = f->height * 4 / 5; if (px > 38) px = 38; if (px < 6) px = 6; pen += (px << 4) + track; prev = -1; any = 1; continue; } char u[5]; int n = 0; if (cp < 0x800) { u[n++] = (char)(0xc0 | (cp >> 6)); u[n++] = (char)(0x80 | (cp & 63)); } else { u[n++] = (char)(0xe0 | (cp >> 12)); u[n++] = (char)(0x80 | ((cp >> 6) & 63)); u[n++] = (char)(0x80 | (cp & 63)); } u[n] = 0; int adv = arm_txt((pen + 8) >> 4, ytop + f->height / 10, u, c, f->height * 4 / 5, 256, draw); if (!adv) adv = f->height * 4 / 5; pen += (adv << 4) + track; prev = -1; any = 1; continue; } gi = qmark(f); blob = asset_blob; } else { g = eg; goto have; } }')
   if slots:
    gfx=gfx.replace('int arm_txt(', '#define SLOTS %d\n'%slots+read(here/'bitmap.inc')+'\nint arm_txt(',1)
    gfx=gfx.replace('int arm_txt(int x,int y,const char *s,u32 c,int size,int ratio,int draw){',
     'int arm_txt(int x,int y,const char *s,u32 c,int size,int ratio,int draw){return arm_txt_cached(x,y,s,c,size,ratio,draw);}\nstatic int arm_txt_unused(int x,int y,const char *s,u32 c,int size,int ratio,int draw){',1)
   srcs[1]=emit('gfx.c',gfx)
  if name=='standard':
   srcs[7]=emit('assets.c',assets)
   srcs+=[here/'s9_std_stub.c']
  else:
   a=read(pc/'adapter.c').split('void gd_next_mode')[0]
   a=re.sub(r'int nm_language.*','',a).replace('#include <stdio.h>','static int copystr(char*b,int n,const char*f,const char*s){int i=0;while(i+1<n&&s[i]){b[i]=s[i];i++;}if(n)b[i]=0;return i;}').replace('#include <string.h>','extern void *memset(void*,int,unsigned);extern void *memcpy(void*,const void*,unsigned);').replace('snprintf(','copystr(')
   a=a.replace('static int lvf;', 'static volatile int lvf;').replace('broken,mode=1;','broken;static volatile int mode=1;')
   s=read(pc/'s9_g100d.c').split('/* build 3 test hooks')[0]
   s=s.replace('int s9_enabled, s9_guide = 1','int s9_enabled=1, s9_guide = 0')
   if lean:
    from slim import reduce
    a,s,assets=reduce(a,s,assets,out,pc,name)
    s=s.replace('if (keyis(key, n, "s9.on")) s9_enabled = num(&v) ? 1 : 0;','if (keyis(key, n, "s9.on")) s9_enabled = 1;')
   srcs[7]=emit('assets.c',assets)
   srcs+=[emit('adapter.c',a),emit('s9.c',s)]
 objs=[]
 for p in srcs:
  o=out/(p.stem+'.o');objs.append(str(o))
  if p.parent in (out,pc,pc/'out',here) or p.stem in ('can_g100d_generated','gfx') or not o.exists() or o.stat().st_mtime<p.stat().st_mtime or p==sim/'menu_g100d_port.c':
   cf=['-O2' if f=='-Os' else f for f in flags] if (full and p.stem in ('can_g100d_generated','gfx')) else flags
   run([*cf,'-c',str(p),'-o',str(o)])
 ld=read(app/'src/g100d_v9.ld')
 if lean and name!='standard':ld=ld.replace('*cube.o(', '*s9.o(.bss.rows .bss.nv .bss.nvpg .bss.subs .bss.lab .bss.val)\n        *cube.o(')
 if slots:
  ld=ld.replace('    /* Diagnostic state','''    .far_ldr (NOLOAD) : { . = ALIGN(64); __far_ldr_start = .; *can_g100d_generated.o(.bss.cols .bss.ramp_tab) . = ALIGN(64); __far_ldr_end = .; } > LDR
    .glyphcache (NOLOAD) : { __cache_start = .; *(.glyphcache) __cache_end = .; } > LDR
    ASSERT(__cache_end <= 0x053E50C0,"Glyph scratch overlaps diagnostic state")
    /* Diagnostic state''')
 elif full:
  ld=ld.replace('    /* Diagnostic state','''    .far_ldr (NOLOAD) : { __far_ldr_start = .; __far_ldr_end = .; } > LDR
    /* Diagnostic state''')
 def link(script,tag):
  keep='s9_init s9_open s9_key s9_draw s9_touch s9_tick s9_cfg_save s9_cfg_line s9_native_poll gd_ui_msg_hook gd_ui_exec gd_menu_step gd_runtime_init'
  if name!='standard':keep+=' nm_init toggle_lvf gd_ui_step'
  opt=['-Wl,-u,'+x for x in keep.split()] if full else []
  return sp.run([cc,'-mcpu=cortex-a7','-mthumb','-nostdlib','-Wl,--gc-sections',*opt,'-Wl,-Map='+str(out/(tag+'.map')),'-T',str(emit(tag+'.ld',script)),'-o',str(out/(tag+'.elf')),*objs,'-lgcc'],text=True,capture_output=True)
 tag='layout'
 r=link(ld,tag)
 if r.returncode:
  print(r.stderr[-900:])
  tag='measure'
  wide=ld.replace('LENGTH = 0x40000','LENGTH = 0x90000').replace('0x05340000,','0x052F0000,').replace('LENGTH = 0x70000','LENGTH = 0x200000').replace('0x053E50C0','0x05480000')
  r=link(wide,tag)
  if r.returncode:sys.exit(r.stderr[-1350:])
 nm=sp.check_output([tool+'nm.exe','-n',str(out/(tag+'.elf'))],text=True)
 sy={x[2]:int(x[0],16) for line in nm.splitlines() if len(x:=line.split())==3}
 assert sy['__bss_start']%64==0
 for sym,val in re.findall(r'"(\w+_tramp)":\s+(0x\w+)',read(app/'src/build_app.py')):assert sy[sym]&~1==int(val,16)
 if full and name!='standard':
  for x in 'nm_items nm_values nm_s9_rows s9_draw gdart s9_key'.split():assert x in sy,x
 if name=='standard':
  for x in 'gd_font_service gd_worker gd_ui_msg_hook gd_runtime_init'.split():assert x in sy,x
  for x in 'nm_items nm_values nm_s9_rows gdart asset_blob_s9 F_S9P_g'.split():assert x not in sy,x
 used=[sy['__img_end']-0x5380000,sy['__bss_end']-sy['__bss_start'],sy['__far_end']-sy['__far_start']]
 report=dict(case=name,link=tag,used=used,left=[cap-u for cap,u in zip([0x650c0,0xaf40,0x40000],used)])
 if slots:
  assert tag=='layout' and sy['__cache_start']>=sy['__img_end'] and sy['__cache_end']<=sy['__bss_start']
  report['scratch']=sy['__cache_end']-sy['__cache_start']
  report['image_free_after_scratch']=sy['__bss_start']-sy['__cache_end']
 print(report,flush=True);emit('result.json',json.dumps(report))
 if tag=='layout':
  sp.check_call([tool+'objcopy.exe','-O','binary',str(out/(tag+'.elf')),str(out/'G100DLDR.BIN')])
for name in sys.argv[1:]:make(name)
