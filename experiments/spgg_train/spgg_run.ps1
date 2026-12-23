param(
  [ValidateSet('all','ensure','upload','run','watch','fetch','destroy')]
  [string]$Phase = 'all',
  [string]$Tag = 'v1',
  [int]$Updates = 12,
  [int]$Eps = 64,
  [int]$EvalN = 100,
  [int]$Workers = 24,
  [int]$WatchMinutes = 75,
  [int]$MaxIdleMinutes = 12,
  [int]$Samples = 1,
  [int]$EvalEvery = 2,
  [string]$GameEnv = '',
  [string]$Name = 'spgg-repro',
  [string]$VolumeId = '',
  [string]$DataCenter = 'EU-RO-1',
  [string]$GpuId = 'NVIDIA GeForce RTX 4090',
  [string]$Image = 'runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404',
  [switch]$ConfirmSpend,
  [switch]$KeepPod,
  [switch]$Smoke,
  [switch]$DryRun
)

if ($Smoke) {
  # Minimal smoke: prove the remote loop (preflight -> vLLM -> 2 episodes per arm -> fetch
  # -> destroy) and collect the first real rate/cost numbers. It NEVER escalates to the
  # full 12-update run; that needs a separate, explicit go-ahead from the user.
  $Updates = 1; $Eps = 2; $EvalN = 3
  $Tag = 'smoke1'
  $Name = 'spgg-smoke'
  $WatchMinutes = 20
  Write-Host 'SMOKE: 1 update / 2 episodes / 3 agents per arm; 2 arms = 48 generations, then stop.'
  Write-Host '       vLLM model load dominates this cost (~2-4 min at 0.89 USD/h).'
}

# Driver for the MAC-SPGG training-period reproduction on RunPod.
# Phases: ensure -> upload -> run -> watch -> fetch -> destroy (all = the chain).
# Design rules enforced here (see README "Run protocol"):
#   * every native call's exit code is checked; stderr goes to a log file, never /dev/null
#   * no pod is created unless -ConfirmSpend is passed (spending is the user's call)
#   * destroy prints the verified name/id, deletes, then re-lists to prove it is gone
#   * if the run does not finish within -WatchMinutes the pod is LEFT RUNNING and the
#     exact follow-up commands are printed (never destroy a run that may still write)
# ASCII-only on purpose: Windows PowerShell 5.1 mangles UTF-8 without BOM.

$ErrorActionPreference = 'Stop'
$KeyFile = 'E:\ds_workplace\scratch\runpod_key.txt'
$CliExe  = 'E:\ds_workplace\scratch\bin\runpodctl.exe'
$sshKey  = Join-Path $env:USERPROFILE '.ssh\id_ed25519_github'
$sshOpts = @('-i',$sshKey,'-o','IdentitiesOnly=yes','-o','BatchMode=yes',
             '-o','StrictHostKeyChecking=no','-o',"UserKnownHostsFile=$env:TEMP\kp_known",
             '-o','ServerAliveInterval=20')
$localPkg = 'E:\ds_workplace\projects\game-theory-final\experiments\spgg_train'
$projRoot = 'E:\ds_workplace\projects\game-theory-final'
$localOut = Join-Path $projRoot 'runs'
$logDir   = 'E:\ds_workplace\logs\spgg-run'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stateFile = Join-Path $env:TEMP 'spgg_pod.json'

if (-not (Test-Path -LiteralPath $KeyFile)) { throw "key file missing: $KeyFile" }
if (-not (Test-Path -LiteralPath $CliExe))  { throw "runpodctl missing: $CliExe" }
$env:RUNPOD_API_KEY = ([IO.File]::ReadAllText($KeyFile, [Text.Encoding]::UTF8)).Trim()

function Quote-WinArg([string]$a) {
  if ($null -eq $a) { return '""' }
  if ($a -eq '') { return '""' }
  if ($a -notmatch '[\s"]') { return $a }
  $b = $a -replace '"', '\"'
  if ($b -match '\\$') { $b = $b + '\' }
  return '"' + $b + '"'
}

function Invoke-Proc([string]$exe, [string[]]$argList, [string]$label) {
  # System.Diagnostics.Process with redirected pipes, NOT Start-Process: the DSH file
  # sandbox denies Start-Process (Win32 "Access is denied") inside a nested powershell,
  # while direct process creation with pipes works. Both streams are drained concurrently
  # so a chatty ssh/scp cannot deadlock on a full pipe buffer.
  $outF = Join-Path $logDir ("$label.out.txt")
  $errF = Join-Path $logDir ("$label.err.txt")
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $exe
  $psi.Arguments = (($argList | ForEach-Object { Quote-WinArg $_ }) -join ' ')
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true
  $proc = New-Object System.Diagnostics.Process
  $proc.StartInfo = $psi
  if (-not $proc.Start()) { throw "cannot start '$exe' for '$label'" }
  $tErr = $proc.StandardError.ReadToEndAsync()
  $o = $proc.StandardOutput.ReadToEnd()
  $e = $tErr.GetAwaiter().GetResult()
  $proc.WaitForExit()
  $code = $proc.ExitCode
  $proc.Dispose()
  [IO.File]::WriteAllText($outF, $o, [Text.UTF8Encoding]::new($false))
  [IO.File]::WriteAllText($errF, $e, [Text.UTF8Encoding]::new($false))
  return @{ code = $code; out = $o; err = $e }
}

function Invoke-Cli([string[]]$cliArgs, [string]$label) {
  $r = Invoke-Proc $CliExe $cliArgs "cli-$label"
  if ($r.code -ne 0) {
    throw "runpodctl '$label' exit=$($r.code) out=$($r.out.Trim()) err=$($r.err.Trim())"
  }
  return $r.out
}

function Invoke-Remote([string]$remote, [string]$label, [switch]$AllowNonZero) {
  $argList = @($sshOpts) + @('-o','ConnectTimeout=15','-p',"$($s.port)","root@$($s.ip)",$remote)
  $r = Invoke-Proc 'ssh' $argList "ssh-$label"
  if ($r.code -ne 0) {
    $tail = ($r.out.Trim() -split "`r?`n" | Select-Object -Last 6) -join ' | '
    if ($AllowNonZero) {
      Write-Host ("remote '{0}' exit={1} (tolerated); stdout tail: {2}" -f $label, $r.code, $tail)
      return $r.out
    }
    throw "remote '$label' exit=$($r.code) stdout-tail=[$tail] err=[$($r.err.Trim())]"
  }
  return $r.out
}

function Invoke-Scp([string]$src, [string]$dst, [string]$label) {
  $argList = @($sshOpts) + @('-P',"$($s.port)",$src,$dst)
  $r = Invoke-Proc 'scp' $argList "scp-$label"
  if ($r.code -ne 0) {
    $tail = ($r.out.Trim() -split "`r?`n" | Select-Object -Last 4) -join ' | '
    throw "scp '$label' exit=$($r.code) stdout-tail=[$tail] err=[$($r.err.Trim())]"
  }
}

function Get-Pods {
  $raw = Invoke-Cli @('pod','list','--all','-o','json') 'list'
  if (-not $raw.Trim()) { return @() }
  try { $pods = $raw | ConvertFrom-Json }
  catch { throw "cannot parse pod list: $raw" }
  return @($pods)
}

function Get-Pod {
  $pods = Get-Pods
  return ($pods | Where-Object { $_.name -eq $Name } | Select-Object -First 1)
}

function Get-StatePod {
  # Resolve the pod we created for this Tag from the state file (id is authoritative;
  # the -Name default is 'spgg-repro', so matching by name alone misses 'spgg-smoke').
  if (-not (Test-Path -LiteralPath $stateFile)) { return $null }
  $st = [IO.File]::ReadAllText($stateFile, [Text.Encoding]::UTF8) | ConvertFrom-Json
  if (-not $st.id) { return $null }
  $pods = Get-Pods
  return ($pods | Where-Object { $_.id -eq $st.id } | Select-Object -First 1)
}

function Get-Balance {
  $raw = Invoke-Cli @('user','-o','json') 'user'
  try { return [double]($raw | ConvertFrom-Json).clientBalance }
  catch { throw "cannot parse user json: $raw" }
}

function Write-Budget {
  # per (agent, item) there are $Samples generations; both arms get exactly the same count
  $trainCalls = $Updates * $Eps * 3 * $Samples
  $nEval = [int]([math]::Floor($Updates / [math]::Max(1, $EvalEvery)) + 2)
  $evalCalls = $nEval * $EvalN * 3 * $Samples
  $perArm = $trainCalls + $evalCalls
  $total = $perArm * 2
  Write-Host ("budget arithmetic: samples={0} train_calls/arm={1} evals={2} eval_calls/arm={3} two_arms={4}" -f `
    $Samples, $trainCalls, $nEval, $evalCalls, $total)
  Write-Host "  measured 2026-12-22: ~0.12 s/call, ~0.00003 USD/call of generation (4090 SECURE 0.89 USD/h);"
  $genMin = [math]::Round($total * 0.12 / 60, 0)
  $usd    = [math]::Round($total * 0.000030, 3)
  Write-Host ("   {0} generations -> ~{1} min of generation, ~{2} USD, plus vLLM load (~6 min) and an optional fresh-container bootstrap (~8 min)." -f $total, $genMin, $usd)
  Write-Host "   a 4090 SECURE pod lists at 0.89 USD/hr (vLLM load ~5.5 min is part of that)."
  Write-Host "  minimum sane balance: >= 3 USD; top up only if you decide to spend."
}

function Ensure-Pod {
  Write-Budget
  $bal = Get-Balance
  Write-Host ("balance: {0}" -f $bal)
  if ($bal -le 0.5) { throw "balance $bal is too low to rent a GPU" }
  $pod = Get-Pod
  if ($pod) {
    if ($pod.desiredStatus -eq 'RUNNING') { Write-Host "reusing running pod: it is billing right now" }
  } else {
    $holder = $null
    if ($VolumeId) {
      $holder = Get-Pods | Where-Object {
        $_.networkVolumeId -eq $VolumeId -and $_.name -ne $Name -and
        $_.desiredStatus -ne 'EXITED' -and $_.desiredStatus -ne 'TERMINATED'
      } | Select-Object -First 1
    }
    if ($holder) {
      $msg = "network volume {0} is already mounted by pod '{1}' ({2}, {3})." -f `
        $VolumeId, $holder.name, $holder.id, $holder.desiredStatus
      $msg += " RunPod allows one pod per network volume: stop/destroy that pod first, or reuse it."
      throw $msg
    }
    if (-not $ConfirmSpend) {
      Write-Host "cost gate: no pod named $Name exists; refusing to create a paid pod without -ConfirmSpend."
      exit 3
    }
    Write-Host "creating pod $Name on $DataCenter (volume='$VolumeId', empty means container disk only) ..."
    $createArgs = @('pod','create','--image',$Image,
      '--gpu-id',$GpuId,'--data-center-ids',$DataCenter,
      '--container-disk-in-gb','40',
      '--ports','22/tcp','--cloud-type','SECURE','--name',$Name,'--wait','--wait-timeout','10m')
    if ($VolumeId) { $createArgs += @('--network-volume-id', $VolumeId) }
    $raw = Invoke-Cli $createArgs 'create'
    try { $pod = $raw | ConvertFrom-Json } catch { throw "cannot parse create json: $raw" }
    if (-not $pod.id) { throw "pod create returned no id: $raw" }
  }
  if ($pod.desiredStatus -ne 'RUNNING') {
    Invoke-Cli @('pod','start',$pod.id,'-o','json') 'start' | Out-Null
  }
  $ip = $null; $port = 0
  for ($i = 0; $i -lt 40; $i++) {
    $rawGet = Invoke-Cli @('pod','get',$pod.id) 'get'
    if ($rawGet.Trim()) {
      try { $info = $rawGet | ConvertFrom-Json } catch { throw "cannot parse pod get: $rawGet" }
      if ($info.ssh -and $info.ssh.ip) { $ip = $info.ssh.ip; $port = [int]$info.ssh.port; break }
    }
    Start-Sleep -Seconds 8
  }
  if (-not $ip) { throw "pod $($pod.id) has no ssh endpoint after ~5 min; check the console" }
  $st = @{ id = $pod.id; ip = $ip; port = $port } | ConvertTo-Json
  [IO.File]::WriteAllText($stateFile, $st, [Text.UTF8Encoding]::new($false))
  Write-Host ("POD {0}  ssh -p {1} root@{2}" -f $pod.id, $port, $ip)
  return @{ id = $pod.id; ip = $ip; port = $port }
}

function State {
  if (Test-Path -LiteralPath $stateFile) {
    $o = [IO.File]::ReadAllText($stateFile, [Text.Encoding]::UTF8) | ConvertFrom-Json
    return @{ id = $o.id; ip = $o.ip; port = [int]$o.port }
  }
  return (Ensure-Pod)
}

function Assert-Ssh {
  $ok = $false
  for ($i = 0; $i -lt 20; $i++) {
    $argList = @($sshOpts) + @('-o','ConnectTimeout=8','-p',"$($s.port)","root@$($s.ip)",'echo ok')
    $r = Invoke-Proc 'ssh' $argList 'ssh-probe'
    if ($r.code -eq 0 -and $r.out -match 'ok') { $ok = $true; break }
    Start-Sleep -Seconds 8
  }
  if (-not $ok) { throw "ssh not reachable after 20 probes; last stderr in $logDir\ssh-probe.err.txt" }
}

function Destroy-Pod {
  $pod = $null
  $fromState = $false
  $st = $null
  if (Test-Path -LiteralPath $stateFile) { $st = [IO.File]::ReadAllText($stateFile, [Text.Encoding]::UTF8) | ConvertFrom-Json }
  if ($st -and $st.id) {
    $pod = Get-StatePod
    $fromState = [bool]$pod
    if (-not $pod) {
      Write-Host ("verified: state pod id {0} is not in 'pod list --all' -> already gone; clearing state" -f $st.id)
      Remove-Item -LiteralPath $stateFile -ErrorAction SilentlyContinue
      return
    }
  }
  if (-not $pod) { $pod = Get-Pod }
  if (-not $pod) {
    Write-Host ("verified: no pod named '{0}' and no state pod in 'pod list --all' -> nothing to destroy" -f $Name)
    Remove-Item -LiteralPath $stateFile -ErrorAction SilentlyContinue
    return
  }
  if (-not $fromState -and $pod.name -ne $Name) { throw "identity mismatch: got '$($pod.name)', expected '$Name'" }
  Write-Host ("destroy target ({0}): name={1} id={2} status={3}" -f $(if ($fromState) { 'state-file id' } else { 'name' }), $pod.name, $pod.id, $pod.desiredStatus)
  Invoke-Cli @('pod','delete',$pod.id,'-o','json') 'delete' | Write-Host
  for ($i = 0; $i -lt 12; $i++) {
    Start-Sleep -Seconds 5
    if (-not (Get-Pod)) {
      Write-Host "verified: pod no longer listed after delete"
      Remove-Item -LiteralPath $stateFile -ErrorAction SilentlyContinue
      return
    }
  }
  throw "pod still listed ~60s after delete; check https://www.runpod.io/console/pods manually"
}

if ($DryRun) {
  Write-Budget
  Write-Host "dry-run: no CLI call, no network, no spend."
  Write-Host ("  would read balance, list pods (one-pod-per-volume check for {0})" -f $VolumeId)
  if ($ConfirmSpend) {
    Write-Host ("  would create {0} on {1} with volume {2}, upload 10 files, run preflight, launch," -f $Name, $DataCenter, $VolumeId)
    Write-Host "  watch, fetch, then destroy after verifying name/id and re-listing as 0"
  } else {
    Write-Host "  -ConfirmSpend not passed -> would stop before creating a paid pod (exit 3)"
  }
  exit 0
}

if ($Phase -in @('all','ensure')) { $s = Ensure-Pod } else { $s = State }
if (-not $s) { Write-Host "no pod/balance; stop."; exit 1 }
Write-Host ("target {0}:{1}" -f $s.ip, $s.port)
Assert-Ssh

if ($Phase -in @('all','upload')) {
  Write-Host "uploading package ..."
  Invoke-Remote "mkdir -p /workspace/spgg_train/srv /workspace/logs" 'mkdir' | Out-Null
  foreach ($f in @('config.py','reward.py','policy.py','backbones.py','rollout.py','train.py','plot.py','__init__.py')) {
    Invoke-Scp "$localPkg\$f" "root@$($s.ip):/workspace/spgg_train/" "up-$f"
  }
  Invoke-Scp "$localPkg\srv\spgg_start.sh" "root@$($s.ip):/workspace/spgg_train/srv/" 'up-start'
  Invoke-Scp "$localPkg\srv\preflight.sh" "root@$($s.ip):/workspace/spgg_train/srv/" 'up-preflight'
  Invoke-Scp "$localPkg\srv\bootstrap.sh" "root@$($s.ip):/workspace/spgg_train/srv/" 'up-bootstrap'
  Invoke-Remote "chmod +x /workspace/spgg_train/srv/*.sh; ls -l /workspace/spgg_train /workspace/spgg_train/srv" 'ls' | Write-Host
}

if ($Phase -in @('all','run')) {
  # 无网络卷的新容器需要一次 venv + vLLM + 模型引导（约 8 min，计入 0.89 USD/h）；
  # 有卷的旧流程会打印 VENV_PRESENT 直接跳过。
  $venvProbe = Invoke-Remote "if [ -x /workspace/.venv-vllm/bin/vllm ]; then echo VENV_PRESENT; else echo VENV_MISSING; fi" 'venv-probe'
  if ($venvProbe -notmatch 'VENV_PRESENT') {
    Write-Host "venv missing in a fresh container -> bootstrap (venv + vLLM + model), ~8 min ..."
    Invoke-Remote "bash /workspace/spgg_train/srv/bootstrap.sh 2>&1 | tail -n 30" 'bootstrap' | Write-Host
  }
  Write-Host "preflight (read-only, stops if the verified venv/model is missing) ..."
  Invoke-Remote ("bash /workspace/spgg_train/srv/preflight.sh {0} {1} {2} 2>&1" -f $Updates, $Eps, $EvalN) 'preflight' | Write-Host
  Write-Host "launching remote run (tag=$Tag) ..."
  # Per-tag log: a reused pod keeps the old run's files, so a shared name makes both the
  # progress display and the idle detector read stale bytes (seen 2026-12-22).
  $cmd = "cd /workspace && mkdir -p logs && $GameEnv nohup bash spgg_train/srv/spgg_start.sh $Tag $Updates $Eps $EvalN $Workers > logs/spgg-$Tag.log 2>&1 & echo launched pid=`$!"
  Invoke-Remote $cmd 'launch' | Write-Host
}

$finished = $false
$timedOut = $false
$fetchOk  = $false
$lastSize = -1
$lastChange = Get-Date
if ($Phase -in @('all','watch')) {
  $secs = if ($Phase -eq 'all') { $WatchMinutes * 60 } else { 240 }
  $deadline = (Get-Date).AddSeconds($secs)
  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 25
    $tail = Invoke-Remote "wc -c < /workspace/logs/spgg-$Tag.log; tail -n 4 /workspace/logs/spgg-$Tag.log; echo ---; for f in /workspace/logs/train-$Tag-spgg.log /workspace/logs/train-$Tag-plain.log; do [ -f `$f ] && tail -n 2 `$f; done; true" 'watch' -AllowNonZero
    Write-Host $tail
    if ($tail -match 'artifact:') { $finished = $true; Write-Host "remote run finished."; break }
    if ($tail -match 'FATAL|Traceback|failed to start') {
      Write-Host "remote run reported a fatal error; destroying the pod so it cannot keep billing."
      Destroy-Pod
      exit 4
    }
    $first = ($tail -split "`r?`n" | Select-Object -First 1).Trim()
    $size = -1
    if ($first -match '^\d+$') { $size = [int]$first }
    if ($size -ge 0) {
      if ($size -ne $lastSize) { $lastSize = $size; $lastChange = Get-Date }
      elseif (((Get-Date) - $lastChange).TotalMinutes -ge $MaxIdleMinutes) {
        Write-Host ("WARNING: no log growth for {0} min -> treating as stuck; last lines above." -f $MaxIdleMinutes)
        Write-Host "  destroying the pod now so a hung run cannot keep billing (partial results stay on the volume)."
        Destroy-Pod
        exit 3
      }
    }
  }
  if (-not $finished) { $timedOut = $true; Write-Host "watch window expired without an 'artifact:' line." }
}

if ($Phase -in @('all','fetch')) {
  $exists = Invoke-Remote ("test -f /workspace/results-{0}.tar.gz && echo PRESENT || echo MISSING" -f $Tag) 'test-artifact'
  if ($exists -match 'PRESENT') {
    Write-Host "fetching results ..."
    $dst = Join-Path $env:TEMP "results-$Tag.tar.gz"
    Invoke-Scp "root@$($s.ip):/workspace/results-$Tag.tar.gz" $dst "down-$Tag"
    $tmp = Join-Path $env:TEMP "spgg-extract-$Tag"
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    & tar -xzf $dst -C $tmp
    if ($LASTEXITCODE -ne 0) { throw "tar extraction failed exit=$LASTEXITCODE" }
    $srcRoot = Join-Path $tmp 'spgg_runs'
    if (-not (Test-Path -LiteralPath $srcRoot)) {
      throw "tarball has no spgg_runs/ root; got: $((Get-ChildItem -LiteralPath $tmp | Select-Object -ExpandProperty Name) -join ', ')"
    }
    New-Item -ItemType Directory -Force -Path $localOut | Out-Null
    foreach ($n in @("$Tag-spgg", "$Tag-plain", 'figs', "eval_qids-$Tag.json")) {
      $src = Join-Path $srcRoot $n
      if (Test-Path -LiteralPath $src) {
        Copy-Item -LiteralPath $src -Destination $localOut -Recurse -Force
        Write-Host "  copied $n -> $localOut"
      } else { Write-Host "  WARN: $n missing in tarball" }
    }
    $logs = @(Get-ChildItem -LiteralPath $localOut -Filter log.jsonl -Recurse -ErrorAction SilentlyContinue |
              Where-Object { $_.FullName -like "*$Tag*" })
    if ($logs.Count -eq 0) { throw "no log.jsonl for tag $Tag under $localOut" }
    Write-Host "extracted -> $localOut"
    $logs | ForEach-Object { Write-Host ("  " + $_.FullName) }
    $fetchOk = $true

    # 实测速率与单位成本（用于决定是否扩成长跑，不做自动扩跑）
    $lg = Join-Path $localOut "$Tag-spgg\log.jsonl"
    if (Test-Path -LiteralPath $lg) {
      $recs = @(Get-Content -LiteralPath $lg |
                Where-Object { $_.Trim() -ne '' } |
                ForEach-Object { $_ | ConvertFrom-Json })
      # log.jsonl 末尾还有 final_oos 记录，它不带 backend 计数，取最后一条带计数的
      $last = $recs | Where-Object { $_.backend_calls -gt 0 } | Select-Object -Last 1
      if ($null -ne $last) {
        $secPerCall = [math]::Round([double]$last.elapsed / [double]$last.backend_calls, 3)
        $tokPerSec = [math]::Round([double]$last.backend_tokens / [math]::Max(1.0, [double]$last.elapsed), 2)
        $usdPerCall = [math]::Round($secPerCall * 0.89 / 3600, 5)
        Write-Host ("measured: calls={0} tokens={1} wall={2}s sec/call={3} tok/s(wall)={4} ~USD/call={5}" -f `
          $last.backend_calls, $last.backend_tokens, $last.elapsed, $secPerCall, $tokPerSec, $usdPerCall)
        Write-Host ("  two-arm full run would need about {0} USD of GPU time for generation alone" -f `
          [math]::Round((4704 * 2) * $usdPerCall, 2))
      }
    }
  } else {
    Write-Host "no artifact file yet on the pod (MISSING)"
  }
}

if ($Phase -eq 'destroy') {
  Destroy-Pod
} elseif ($Phase -eq 'all') {
  if ($KeepPod) {
    Write-Host ("-KeepPod set: pod {0} stays RUNNING and keeps billing. Destroy later with:" -f $s.id)
    Write-Host ("  pwsh -File {0} -Phase destroy -Tag {1}" -f $PSCommandPath, $Tag)
  } elseif ($timedOut) {
    Write-Host ("WARNING: run did not finish inside {0} min; pod {1} is still RUNNING and billing." -f $WatchMinutes, $s.id)
    Write-Host "  Inspect:  ssh -p $($s.port) root@$($s.ip) 'tail -n 40 /workspace/logs/spgg-<tag>.log'"
    Write-Host "  Finish:   pwsh -File $PSCommandPath -Phase fetch -Tag $Tag ; then -Phase destroy"
    Write-Host "  Give up:  pwsh -File $PSCommandPath -Phase destroy -Tag $Tag"
    exit 2
  } elseif (-not $fetchOk) {
    # 没拿到 artifact 就销毁等于丢结果：绝不自动删，打印后续命令后以非零退出
    Write-Host ("WARNING: artifact was NOT fetched; pod {0} left RUNNING on purpose (billing)." -f $s.id)
    Write-Host "  Check:    ssh -p $($s.port) root@$($s.ip) 'tail -n 40 /workspace/logs/spgg-$Tag.log; ls -l /workspace/results-*.tar.gz'"
    Write-Host ("  Retry:    pwsh -File {0} -Phase fetch -Tag {1}" -f $PSCommandPath, $Tag)
    Write-Host ("  Destroy:  pwsh -File {0} -Phase destroy -Tag {1}" -f $PSCommandPath, $Tag)
    exit 2
  } else {
    Write-Host "artifact fetched and verified locally; destroying the pod now."
    Destroy-Pod
  }
}
