from pathlib import Path
import subprocess,concurrent.futures,sys,json,hashlib
root=Path(__file__).resolve().parents[1];repo=root.parent;sys.path.insert(0,str(repo/'WW3_CP00/tools'));import save_journal as journal
emu=repo/'WW3_CP04/private/mesen2/Mesen.exe';saves=emu.parent/'Saves';legacy=repo/'WW3_CP01/private/emulator/test-data/SaveDataFolder';out=root/'private/door_cold_n';out.mkdir(exist_ok=True);rom=(root/'private/progress-n.nes').read_bytes()
LUA='''local p=emu.memType.nesDebug;local frames=0;local q=nil;local function r(a)return emu.read(a,p)end
emu.addMemoryCallback(function(a,v)if v==2 then q=assert(io.open([[PATH]],'wb'));q:write(string.char(0xC7));for _,block in ipairs({{0x651,3},{0x657,4},{0x662,3},{0x671,6},{0x6b5,64},{0x6a6,1},{0x87,2},{0xeb,1},{0x5ed,41},{0x619,44},{0x7f13,2},{0x85,2},{0x64d,4}})do for x=block[1],block[1]+block[2]-1 do q:write(string.char(r(x)))end end;q:close()end end,emu.callbackType.write,0x7f10,0x7f10)
emu.addEventCallback(function()frames=frames+1;if q and frames>1150 or frames==1300 then emu.stop(0) end end,emu.eventType.endFrame)
emu.addEventCallback(function()emu.setInput({start=frames>=800 and frames<1150 and frames%90<10},0)end,emu.eventType.inputPolled)'''
def run(row):
 door=row['door'].lower();region=row['region'];name=f'qaN_DC_{door}'; prior=(saves/f'qaN_D_{door}.sav');prior=prior if prior.exists() else legacy/f'qaM_D_{door}.sav';data=prior.read_bytes();rec=journal.newest(data);assert rec and rec.sequence>1;rf=out/(name+'.nes');rf.write_bytes(rom);(saves/(name+'.sav')).write_bytes(data);payload=out/(name+'.payload');lua=out/(name+'.lua');lua.write_text(LUA.replace('PATH',str(payload)),encoding='ascii')
 try:
  p=subprocess.run([str(emu),'--testRunner',str(rf),str(lua),'--debug.scriptWindow.allowIoOsAccess=true'],cwd=emu.parent,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90,capture_output=True);v=payload.read_bytes() if payload.exists() else b'';return {'door':row['door'],'region':region,'exact':p.returncode==0 and v==rec.payload,'payload_sha256':hashlib.sha256(rec.payload).hexdigest(),'source_sequence':rec.sequence}
 except Exception as e:return {'door':row['door'],'region':region,'exact':False,'error':type(e).__name__}
rows=[r for r in json.loads((root/'evidence/door_suite_n.json').read_text()) if r['save_pass']];progress=root/'evidence/door_cold_n.json';results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for v in pool.map(run,rows):
  results.append(v);print(v['door'],v['exact'],flush=True);progress.write_text(json.dumps(results,indent=2))
