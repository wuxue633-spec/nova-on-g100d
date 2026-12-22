import re
from pathlib import Path
def reduce(a,s,assets,out,pc,name):
 # Keep the complete tab sets, but only referenced value pictograms.
 blob=re.search(r'asset_blob_s9\[\]=\{(.*?)\};',assets,re.S)[1]
 src=bytes(map(int,blob.strip().rstrip(',').split(',')));dst=bytearray()
 codes=[int(x,0) for x in re.search(r's9_picto_code\[\d+\]=\{(.*?)\};',assets,re.S)[1].split(',')]
 model=(pc/'model.inc').read_text(encoding='utf8')
 used={int(x) for x in re.findall(r'\{\d+,0,(\d+),65535,0,',model)}-{65535}
 assert all(x in codes or 0x6000<=x<0x6010 for x in used),used
 for family in ['P','IT','IS','IB']:
  g=re.search(r'F_S9'+family+r'_g\[\]=\{(.*?)\};',assets,re.S)[1];new=[]
  for j,row in enumerate(re.findall(r'\{([^}]+)\}',g)):
   start,x,y,w,h,advance=map(int,row.split(','))
   if family=='P' and codes[j] not in used:new.append('{0}');continue
   i=start;left=w*h
   while left:
    t=src[i];i+=1;left-=1+((t&127) if t&128 else t>>4)
    assert left>=0
   if family=='P':assert w*h<=1600
   new.append('{%d,%d,%d,%d,%d,%d}'%(len(dst),x,y,w,h,advance));dst.extend(src[start:i])
  assets=assets.replace(g,','.join(new))
 assets=assets.replace(blob,','.join(map(str,dst)))
 assets=re.sub(r'const font F_S9L=.*?;',r'const font F_S9L={0};',assets)
 print('S9 blob',len(src),'->',len(dst))
 import os
 header=Path(os.environ.get('NOVA_UPSTREAM', str(Path(__file__).resolve().parents[3]/'nova-v100-src/developer/src')))/'natmenu.h';header=header.read_text()
 i=header.index('u16 id;');j=header.index('} nm_item;',i)
 header=header[:i]+'''u16 id,val_first;u8 kind,cls,get_mode,val_count,page_idx[2];
 '''+header[j:]
 (out/'natmenu.h').write_text(header)
 a=a.replace('static int cur[NM_ITEM_COUNT],','static u8 cur[NM_ITEM_COUNT];static int ').replace('i18n_lang()?gd[i].en:gd[i].cn','gd[i].cn')
 model=re.sub(r'(?m)^(\[\d+\]=\{\d+,\d+,"[^"]*",)"[^"]*",',r'\g<1>0,',model)
 (out/'model.inc').write_text(model,encoding='utf8')
 s=s.replace('MAXROWS   300','MAXROWS   232').replace('NV_MAX    200','NV_MAX    48').replace('VMAX 40','VMAX 16').replace('u8 kind, wp, match;', 'u8 kind,wp:2,match:2;')
 s=s.replace('s9_enabled = 0; s9_guide = 1;', 's9_enabled = 1; s9_guide = 0;').replace('nrows = nsubs = ntabs = nnv = 0;', 'nm_init();nrows = nsubs = ntabs = nnv = 0;')
 s=s.replace('static u8 gbuf[64 * 48];','u8 gbuf[1600];').replace('g->w > 64','g->w*g->h>1600 || g->w > 64')
 i=s.index('    int pen = x * 16, prev = -1, ytop')
 s=s[:i]+'''    if(f==&F_S9L){
        int size=(35*sy+128)/256;
        if(sy==256 && sx==256 && (u8)*s>=128)size=36;
        return arm_txt(x,base-size*80/100,s,c,size,sx*256/sy,draw);
    }
 '''+s[i:]
 s=s.replace('static int txt_raw(','''extern int arm_txt(int,int,const char*,u32,int,int,int);
static int txt_raw(''')
 return a,s,assets
