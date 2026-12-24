from pathlib import Path
import subprocess,concurrent.futures,sys,json,hashlib
root=Path(__file__).resolve().parents[1];repo=root.parent;sys.path.insert(0,str(repo/'WW3_CP00/tools'));import save_journal as journal
emu=repo/'WW3_CP04/private/mesen2/Mesen.exe';saves=emu.parent/'Saves';legacy=repo/'WW3_CP01/private/emulator/test-data/SaveDataFolder';out=root/'private/endgame_portal_cold_n';out.mkdir(exist_ok=True);rom=(root/'private/progress-n.nes').read_bytes()
LUA='''local p=emu.memType.nesDebug;local frames=0;local q=nil;local function r(a)return emu.read(a,p)end
emu.addMemoryCallback(function(a,v)if v==2 then q=assert(io.open([[PATH]],'wb'));q:write(string.char(0xC7));for _,block in ipairs({{0x651,3},{0x657,4},{0x662,3},{0x671,6},{0x6b5,64},{0x6a6,1},{0x87,2},{0xeb,1},{0x5ed,41},{0x619,44},{0x7f13,2},{0x85,2},{0x64d,4}})do for x=block[1],block[1]+block[2]-1 do q:write(string.char(r(x)))end end;q:close()end end,emu.callbackType.write,0x7f10,0x7f10)
emu.addEventCallback(function()frames=frames+1;if frames==2000 then local a=assert(io.open([[PATH]]..'.actors','w'));for i=1,26 do if r(0x3d8+i)~=0 then a:write(string.format('%02X:%02X:%02X ' ,i,r(0x3d8+i),r(0x48e+i)))end end;a:close();emu.stop(0) end end,emu.eventType.endFrame)
emu.addEventCallback(function()emu.setInput({start=frames>=800 and frames<1150 and frames%90<10},0)end,emu.eventType.inputPolled)'''
def run(row):
 door=row['door'].lower();region=row['region'];name=f'qaN_PORTAL_COLD_{door}'; prior=(saves/'qaN_FINISH7.sav');data=prior.read_bytes();rec=journal.newest(data);assert rec and rec.sequence>1;rf=out/(name+'.nes');rf.write_bytes(rom);(saves/(name+'.sav')).write_bytes(data);payload=out/(name+'.payload');lua=out/(name+'.lua');lua.write_text(LUA.replace('PATH',str(payload)),encoding='ascii')
 try:
  p=subprocess.run([str(emu),'--testRunner',str(rf),str(lua),'--debug.scriptWindow.allowIoOsAccess=true'],cwd=emu.parent,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90,capture_output=True);v=payload.read_bytes() if payload.exists() else b'';return {'door':row['door'],'region':region,'exact':p.returncode==0 and v==rec.payload,'payload_sha256':hashlib.sha256(rec.payload).hexdigest(),'source_sequence':rec.sequence,'anchor_exact':rec.payload[-8:-6]==bytes.fromhex('9C05'),'actors_at_frame_2000':(out/(name+'.payload.actors')).read_text()}
 except Exception as e:return {'door':row['door'],'region':region,'exact':False,'error':type(e).__name__}
result=run({'door':'9C','region':'05'});print(result);(root/'evidence/endgame_portal_cold_n.json').write_text(json.dumps(result,indent=2))
