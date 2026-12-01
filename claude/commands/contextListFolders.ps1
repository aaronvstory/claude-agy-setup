<#!
.SYNOPSIS
  List a directory as a clean tree for humans AND export machine-readable outputs for automation.

.DESCRIPTION
  Prints a Unicode (or ASCII) tree of folders and files up to a given depth, with sizes and levels.
  Simultaneously, it can emit JSON, NDJSON (one JSON object per line), CSV, and Markdown.
  It is designed to be friendly for visual review and for AI/automation pipelines.

.PARAMETER Path
  Root path to inspect. Defaults to current directory.

.PARAMETER Depth
  How many levels deep to list (0 = only root, 1 = immediate children, 2 = two levels, etc.). Default: 1

.PARAMETER IncludeFiles
  Include files in the listing. On by default; use -NoFiles to only show folders.

.PARAMETER IncludeHidden
  Include hidden/system items. Off by default.

.PARAMETER Include
  Include only names matching these wildcard patterns (applied to file/folder name). Optional.

.PARAMETER Exclude
  Exclude names matching these wildcard patterns (applied to file/folder name). Optional.

.PARAMETER Extensions
  Include only these file extensions (e.g. '.py', '.md'). Case-insensitive. Optional.

.PARAMETER Output
  Console output type: Tree | List | None. Default: Tree.

.PARAMETER UseAscii
  Use ASCII tree characters (+--, |) instead of Unicode (├─, │, └─).

.PARAMETER OutJson
  Write a single JSON array file of all items.

.PARAMETER NdJson
  Also emit line-delimited JSON (one object per line) to the console pipeline.

.PARAMETER OutCsv
  Write a CSV export of core fields.

.PARAMETER OutTree
  Write the pretty tree output to a text file.

.PARAMETER MarkdownPath
  Write a Markdown file containing the tree (in a fenced code block) and a summary.

.PARAMETER MarkdownTimestamp
  If set and -MarkdownPath is not provided, auto-generate a timestamped Markdown file in the root
  named directory-tree_yyyyMMdd_HHmmss.md.

.PARAMETER PassThru
  Also return the item objects to the pipeline (useful in scripts).

.EXAMPLE
  .\contextListFolders.ps1 -Path C:\Project -Depth 3 -OutJson tree.json -OutCsv tree.csv -MarkdownPath tree.md -NdJson -PassThru

.NOTES
  Use with PowerShell -NoProfile to avoid startup banner lines.
#>
param(
  [Parameter(Position=0)]
  [string]$Path = (Get-Location).Path,

  [ValidateRange(0, 100)]
  [int]$Depth = 1,

  [Alias('Files')] [bool]$IncludeFiles = $true,
  [switch]$IncludeHidden,
  [string[]]$Include,
  [string[]]$Exclude,
  [string[]]$Extensions,

  [ValidateSet('Tree','List','None')]
  [string]$Output = 'Tree',
  [switch]$UseAscii,

  [string]$OutJson,
  [switch]$NdJson,
  [string]$OutCsv,
  [string]$OutTree,
  [string]$MarkdownPath,
  [switch]$MarkdownTimestamp,

  [switch]$PassThru
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-VerboseLine {
  param([string]$Message)
  Write-Verbose $Message
}

function Format-Size {
  param([long]$Bytes)
  if ($null -eq $Bytes) { return '' }
  $sizes = 'B','KB','MB','GB','TB','PB'
  if ($Bytes -lt 1) { return '0 B' }
  $i = [Math]::Floor([Math]::Log([double]$Bytes, 1024))
  if ($i -ge $sizes.Count) { $i = $sizes.Count - 1 }
  $num = $Bytes / [Math]::Pow(1024, $i)
  return ('{0:N2} {1}' -f $num, $sizes[$i])
}

function Join-RelativePath {
  param(
    [string]$Root,
    [string]$Full
  )
  try {
    $rel = Resolve-Path -LiteralPath $Full -Relative -ErrorAction Stop
    if ($rel -is [System.Array]) { return $rel[0] }
    return $rel
  } catch {
    # Fallback manual trim
    if ($Full -like "$Root*") { return $Full.Substring($Root.Length).TrimStart(@('\','/')) }
    return $Full
  }
}

function Test-MatchFilters {
  param(
    [System.IO.FileSystemInfo]$Item,
    [string[]]$Include,
    [string[]]$Exclude,
    [string[]]$Extensions
  )
  $name = $Item.Name

  if ($Extensions -and -not $Item.PSIsContainer) {
    $ext = [System.IO.Path]::GetExtension($name)
    $matchExt = $false
    foreach ($e in $Extensions) { if ($ext -ieq $e) { $matchExt = $true; break } }
    if (-not $matchExt) { return $false }
  }

  if ($Include) {
    $includeOk = $false
    foreach ($pat in $Include) { if ($name -like $pat) { $includeOk = $true; break } }
    if (-not $includeOk) { return $false }
  }
  if ($Exclude) {
    foreach ($pat in $Exclude) { if ($name -like $pat) { return $false } }
  }
  return $true
}

function Get-ChildSafe {
  param(
    [string]$Path,
    [switch]$IncludeHidden
  )
  $ea = 'SilentlyContinue'
  try {
    $items = Get-ChildItem -LiteralPath $Path -Force:$IncludeHidden -ErrorAction $ea
    return $items
  } catch {
    return @()
  }
}

# Unicode set (default)
$TreeChars = if ($UseAscii) {
  [pscustomobject]@{ Pipe='|   '; Space='    '; Tee='+-- '; Last='\\-- ' }
} else {
  [pscustomobject]@{ Pipe='│   '; Space='    '; Tee='├── '; Last='└── ' }
}

# Validate and normalize root
$rootPath = Resolve-Path -LiteralPath $Path -ErrorAction Stop
$rootPath = $rootPath.ProviderPath

# Collect items and also build a pretty tree
$items = New-Object System.Collections.Generic.List[object]
$treeLines = New-Object System.Collections.Generic.List[string]

# Root header line for tree
$rootInfo = Get-Item -LiteralPath $rootPath -ErrorAction Stop
$rootSize = if ($rootInfo.PSIsContainer) { $null } else { $rootInfo.Length }
$rootObj = [pscustomobject]@{
  Type          = if ($rootInfo.PSIsContainer) { 'Directory' } else { 'File' }
  Name          = $rootInfo.Name
  FullName      = $rootInfo.FullName
  RelativePath  = '.'
  Level         = 0
  SizeBytes     = $rootSize
  Size          = if ($null -ne $rootSize) { Format-Size $rootSize } else { '' }
  Extension     = [System.IO.Path]::GetExtension($rootInfo.Name)
  IsHidden      = [bool]($rootInfo.Attributes -band [IO.FileAttributes]::Hidden)
  LastWriteTime = $rootInfo.LastWriteTime
  CreationTime  = $rootInfo.CreationTime
  Attributes    = $rootInfo.Attributes.ToString()
}
$items.Add($rootObj) | Out-Null
$treeLines.Add("$($rootInfo.Name)") | Out-Null

function Add-Children {
  param(
    [string]$Directory,
    [int]$Level,
    [int]$MaxDepth,
    [string[]]$PrefixParts
  )
  if ($Level -ge $MaxDepth) { return }

  $children = @(Get-ChildSafe -Path $Directory -IncludeHidden:$IncludeHidden)
  if (-not $children -or $children.Count -eq 0) { return }

  # Filter and sort: directories first, then files, name ascending
  $children = @($children | Where-Object {
    if (-not $_.PSIsContainer -and -not $IncludeFiles) { return $false }
    if (-not $IncludeHidden) {
      if ($_.Attributes -band [IO.FileAttributes]::Hidden) { return $false }
      if ($_.Attributes -band [IO.FileAttributes]::System) { return $false }
    }
    if ($_.PSIsContainer) {
      # For directories, apply only Exclude patterns (and always keep for traversal)
      if ($Exclude) {
        $n = $_.Name; if ($Exclude | Where-Object { $n -like $_ }) { return $false }
      }
      return $true
    } else {
      # For files, apply full filter set
      return (Test-MatchFilters -Item $_ -Include $Include -Exclude $Exclude -Extensions $Extensions)
    }
  } | Sort-Object @{Expression = { -not $_.PSIsContainer }}, Name)

  for ($i = 0; $i -lt $children.Count; $i++) {
    $child = $children[$i]
    $isLast = ($i -eq $children.Count - 1)

    $childSize = if ($child.PSIsContainer) { $null } else { $child.Length }
    $rel = Join-RelativePath -Root $rootPath -Full $child.FullName

    $obj = [pscustomobject]@{
      Type          = if ($child.PSIsContainer) { 'Directory' } else { 'File' }
      Name          = $child.Name
      FullName      = $child.FullName
      RelativePath  = $rel
      Level         = $Level + 1
      SizeBytes     = $childSize
      Size          = if ($null -ne $childSize) { Format-Size $childSize } else { '' }
      Extension     = [System.IO.Path]::GetExtension($child.Name)
      IsHidden      = [bool]($child.Attributes -band [IO.FileAttributes]::Hidden)
      LastWriteTime = $child.LastWriteTime
      CreationTime  = $child.CreationTime
      Attributes    = $child.Attributes.ToString()
    }
    $items.Add($obj) | Out-Null

    # Build tree prefix
    $prefix = ''
    if ($PrefixParts) {
      foreach ($p in $PrefixParts) { $prefix += $p }
    }
    $connector = if ($isLast) { $TreeChars.Last } else { $TreeChars.Tee }

    $sizeText = if ($child.PSIsContainer) { '' } else { '  ' + (Format-Size $child.Length) }
    $treeLines.Add($prefix + $connector + $child.Name + $sizeText) | Out-Null

    if ($child.PSIsContainer) {
      $nextPrefixParts = @()
      if ($PrefixParts) { $nextPrefixParts += $PrefixParts }
      $nextPrefixParts += if ($isLast) { $TreeChars.Space } else { $TreeChars.Pipe }
      Add-Children -Directory $child.FullName -Level ($Level + 1) -MaxDepth $MaxDepth -PrefixParts $nextPrefixParts
    }
  }
}

if ($rootInfo.PSIsContainer) {
  Add-Children -Directory $rootPath -Level 0 -MaxDepth $Depth -PrefixParts @()
}

# Build header for console/markdown
$context = [pscustomobject]@{
  RootPath   = $rootPath
  Depth      = $Depth
  Generated  = (Get-Date).ToString('yyyy-MM-dd HH:mm:ssK')
  Host       = $env:COMPUTERNAME
  Username   = $env:USERNAME
  ItemCount  = $items.Count
  DirCount   = (@($items | Where-Object { $_.Type -eq 'Directory' })).Count
  FileCount  = (@($items | Where-Object { $_.Type -eq 'File' })).Count
}

# Console output
switch ($Output) {
  'Tree' {
    Write-Host ("Folder Path: {0}" -f $context.RootPath)
    Write-Host ("Depth: {0}" -f $context.Depth)
    $treeLines | ForEach-Object { Write-Host $_ }
    Write-Host ("`nSummary: {0} items ({1} dirs, {2} files)" -f $context.ItemCount, $context.DirCount, $context.FileCount)
  }
  'List' {
    # Tabular list with level
    $items | Select-Object Type, Level, RelativePath, Name, Size, LastWriteTime | Format-Table -AutoSize
  }
  'None' { }
}

# Auto-naming for Markdown if requested
if ($MarkdownTimestamp -and -not $MarkdownPath) {
  $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
  $MarkdownPath = Join-Path $rootPath ("directory-tree_{0}.md" -f $stamp)
}

# Optional outputs
if ($OutTree) {
  $header = @(
    "Folder Path: $($context.RootPath)",
    "Depth: $($context.Depth)",
    ''
  )
  Set-Content -LiteralPath $OutTree -Value ($header + $treeLines) -Encoding UTF8
}

if ($MarkdownPath) {
  $md = @()
  $md += "# Directory Tree"
  $md += ''
  $md += ("- Root: {0}" -f $context.RootPath)
  $md += ("- Depth: {0}" -f $context.Depth)
  $md += ("- Generated: {0}" -f $context.Generated)
  $md += ("- Items: {0} (Dirs: {1}, Files: {2})" -f $context.ItemCount, $context.DirCount, $context.FileCount)
  $md += ''
  $md += '```text'
  $md += $treeLines
  $md += '```'
  $md += ''
  $md += '## Data Schema'
  $md += 'Each row/object has: Type, Name, FullName, RelativePath, Level, SizeBytes, Size, Extension, IsHidden, LastWriteTime, CreationTime, Attributes.'
  Set-Content -LiteralPath $MarkdownPath -Value $md -Encoding UTF8
}

if ($OutJson) {
  $items | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $OutJson -Encoding UTF8
}

if ($NdJson) {
  $items | ForEach-Object { $_ | ConvertTo-Json -Compress }
}

if ($OutCsv) {
  $items |
    Select-Object Type,Level,RelativePath,Name,SizeBytes,Size,Extension,IsHidden,LastWriteTime,CreationTime,FullName,Attributes |
    Export-Csv -LiteralPath $OutCsv -UseCulture -NoTypeInformation
}

if ($PassThru) {
  $items
}
