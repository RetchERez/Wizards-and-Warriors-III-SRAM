param([string]$Mode='load',[string]$Save='-',[string]$Output='', [string]$Log='', [string]$Rom='')
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$base=(Resolve-Path (Join-Path $root '..\WW3_CP04\private\bizhawk')).Path
$qa=(Resolve-Path (Join-Path $root 'private\hawkqa\bin\Debug\net6.0')).Path
if($Rom){$rom=(Resolve-Path $Rom).Path}else{$rom=(Resolve-Path (Join-Path $root 'private\return-l.nes')).Path}
if($Save -ne '-'){$Save=(Resolve-Path $Save).Path}
[Reflection.Assembly]::LoadFrom("$qa\BizHawk.Common.dll")|Out-Null
[Reflection.Assembly]::LoadFrom("$qa\BizHawk.Emulation.Common.dll")|Out-Null
$core=[Reflection.Assembly]::LoadFrom("$qa\BizHawk.Emulation.Cores.dll")
$a=[Reflection.Assembly]::LoadFrom("$qa\HawkQA.dll")
$originalConsole=[Console]::Out
if($Log){$writer=[IO.StreamWriter]::new($Log);$writer.AutoFlush=$true;[Console]::SetOut($writer)}
Push-Location $base
try{
$core.GetType('BizHawk.Emulation.Cores.Nintendo.NES.BootGodDb').GetMethod('Initialize').Invoke($null,@("$base\gamedb"))
$argv=@($rom,"$base\gamedb\gamedb_nes.txt",$Save,$Mode)
if($Output){$argv+=($Output)}
$a.EntryPoint.Invoke($null,@(,[string[]]$argv))
}finally{Pop-Location; if($Log){[Console]::SetOut($originalConsole);$writer.Dispose()}}


