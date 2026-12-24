from pathlib import Path
import subprocess,concurrent.futures,sys,json
root=Path(__file__).resolve().parents[1]; repo=root.parent
sys.path.insert(0,str(repo/'WW3_CP00/tools'));import save_journal as journal
original=(repo/'WW3_CP01/private/original.nes').read_bytes(); b=original[16+5*32768:16+6*32768]
rom=(root/'private/progress-n.nes').read_bytes(); seed=bytearray(journal.newest((repo/'WW3_CP03/private/interior-save-d.txt.srm').read_bytes()).payload)+b'\0\0'+b'\x12\x34\x56\x80'; seed[0]=0xc7
emulator=repo/'WW3_CP04/private/mesen2/Mesen.exe'; saves=emulator.parent/'Saves';out=root/'private/door_suite_n';out.mkdir(exist_ok=True)
LUA='''local f=assert(io.open([[PATH]],'w'));local frames=0;local p=emu.memType.nesDebug;local function r(a)return emu.read(a,p)end
emu.addMemoryCallback(function(a,v)if v==2 then local q=assert(io.open([[PATH]]..'.payload','wb'));q:write(string.char(0xC7));for _,block in ipairs({{0x651,3},{0x657,4},{0x662,3},{0x671,6},{0x6b5,64},{0x6a6,1},{0x87,2},{0xeb,1},{0x5ed,41},{0x619,44},{0x7f13,2},{0x85,2},{0x64d,4}})do for x=block[1],block[1]+block[2]-1 do q:write(string.char(r(x)))end end;q:close()end end,emu.callbackType.write,0x7f10,0x7f10)
emu.addEventCallback(function()frames=frames+1;if frames==1220 or frames==1530 then f:write(string.format('%d,%02X,%02X,%02X,%02X,%02X,%02X,%02X,%02X,%02X,%02X,%04X,%02X%02X\\n',frames,r(0xb6),r(0x7f13),r(0x7f14),r(0x7f10),r(0x3d8),r(0x88),r(0xeb),r(0x87),r(0xa2),r(0xa5),0,r(0x2d1),r(0x2d0)));f:flush()end;if frames==1530 then f:close();emu.stop(0)end end,emu.eventType.endFrame)
emu.addEventCallback(function()emu.setInput({start=(frames>=800 and frames<1150 and frames%90<10) or (frames>=1240 and frames<1470 and frames%31<8 and r(0x7f10)~=1),select=frames>=1240 and frames<1470 and frames%31<8 and r(0x7f10)~=1},0)end,emu.eventType.inputPolled)'''
def run(pair):
    door,region=pair;name=f'qaN_D_{door:02x}';rfile=out/(name+'.nes');rfile.write_bytes(rom);rec=seed[:];rec[-8:-6]=bytes([door,region]);enc=journal.encode(1,rec);save=saves/(name+'.sav');save.write_bytes(enc+b'\0'*(8192-len(enc)));log=out/(name+'.txt');lua=out/(name+'.lua');lua.write_text(LUA.replace('PATH',str(log)),encoding='ascii')
    try:
        p=subprocess.run([str(emulator),'--testRunner',str(rfile),str(lua),'--debug.scriptWindow.allowIoOsAccess=true'],cwd=emulator.parent,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90,capture_output=True)
        vals=[l.split(',') for l in log.read_text().strip().splitlines()] if log.exists() else []; record=journal.newest(save.read_bytes()); payload=log.with_suffix('.txt.payload'); valid=p.returncode==0 and len(vals)==2 and int(vals[0][1],16)==region and int(vals[0][2],16)==door and int(vals[0][3],16)==region and vals[0][4]=='02' and payload.exists() and payload.read_bytes()==rec; saved=valid and vals[1][4]=='01' and record is not None and record.sequence>1 and record.payload[-8:-6]==bytes([door,region]);return {'region':f'{region:02X}','door':f'{door:02X}','exit':p.returncode,'sample':vals,'load_pass':valid,'save_pass':saved,'sequence':record.sequence if record else None}
    except Exception as e:return {'region':f'{region:02X}','door':f'{door:02X}','load_pass':False,'save_pass':False,'error':str(e)}
pairs=[(d,r) for r in range(1,0x5c) for d in b[0x79af+b[0x7aac+r]:0x79af+b[0x7aad+r]]];assert len(pairs)==231 and len(set(d for d,r in pairs))==231
progress=root/'evidence/door_suite_n.json';rows=[];progress.write_text(json.dumps(rows,indent=2))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for row in pool.map(run,pairs):
        rows.append(row);print(row['door'],row['region'],row['load_pass'],row['save_pass'],flush=True);progress.write_text(json.dumps(rows,indent=2))
print('TOTAL',len(rows),'LOAD',sum(r['load_pass'] for r in rows),'SAVE',sum(r['save_pass'] for r in rows),flush=True)

