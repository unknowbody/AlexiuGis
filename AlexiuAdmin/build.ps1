$ErrorActionPreference = "Stop"

function Add-BundledNodeToPath {
  $nodeDir = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin"
  if (Test-Path (Join-Path $nodeDir "node.exe")) {
    $env:PATH = "$nodeDir;$env:PATH"
  }
}

function Resolve-Node {
  $cmd = Get-Command node -ErrorAction SilentlyContinue
  if ($cmd) {
    return $cmd.Source
  }

  $bundled = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
  if (Test-Path $bundled) {
    return $bundled
  }

  throw "node was not found. Install Node.js, or run this script from Codex with bundled runtime available."
}

Add-BundledNodeToPath
$node = Resolve-Node
& $node ".\node_modules\vue-tsc\bin\vue-tsc.js" --noEmit
if ($LASTEXITCODE -ne 0) {
  exit $LASTEXITCODE
}
& $node ".\node_modules\vite\bin\vite.js" build --configLoader native --outDir dist-local --emptyOutDir false
