"""Hash every displayed H.264 picture slice and validate its position on the edit timeline."""
import subprocess as sp,json,hashlib,struct
def pictures(p):
 fields=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,flags,pos,size','-of','json',str(p)]))['packets']
 result=[]
 with open(p,'rb') as f:
  for pkt in fields:
   if 'D' in pkt['flags']:continue
   assert int(pkt['pts'])==256*len(result),(str(p),pkt['pts'],len(result)*256)
   f.seek(int(pkt['pos']));raw=f.read(int(pkt['size']));h=hashlib.blake2b(digest_size=16);offset=0;found=False
   while offset<len(raw):
    size=struct.unpack_from('>I',raw,offset)[0];offset+=4;typ=raw[offset]&31
    if typ in (1,2,3,4,5):h.update(raw[offset:offset+size]);found=True
    offset+=size
   assert found and offset==len(raw);result.append(h.hexdigest())
 return result
