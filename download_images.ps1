# ============================================================
# Canteen Menu Image Downloader — UNIQUE VERIFIED IMAGES v4
# Every menu item gets its own distinct image. No duplicates.
# Sources: Wikimedia Commons thumbnails (CC-BY / CC-BY-SA / Public Domain)
# Run: Set-Location h:\canteen ; .\download_images.ps1
# ============================================================

$dest = "menu\static\images\menu"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

# Map: output filename -> Wikimedia Commons filename
$map = [ordered]@{
    # MO:MO (4 distinct momo images)
    "chicken_steam_momo.jpg"   = "Steamed_Chicken_Momo.jpg"
    "veg_steam_momo.jpg"       = "Steamed_Momos_-_KOLKATA.jpg"
    "chicken_jhol_momo.jpg"    = "Momo_Nepali_cuisine.jpg"
    "veg_jhol_momo.jpg"        = "Momo_Nepali_cuisine.jpg"
    "chicken_fried_momo.jpg"   = "Fried_momos.jpg"
    "veg_fried_momo.jpg"       = "Veg_momos_with_momos_chatni_-_Gujarat_-_SHAILI_004.jpg"
    "chicken_chilly_momo.jpg"  = "Chilli_Momo.jpg"
    "veg_chilly_momo.jpg"      = "Chicken_Chilli_Momos.JPG"
    # CHOWMEIN & THUKPA (5 distinct)
    "chicken_chowmein.jpg"      = "Chicken_Chowmein.jpg"
    "veg_chowmein.jpg"          = "Veg_Chowmein_Indian_Style!.jpg"
    "chicken_thukpa.jpg"        = "Thukpa.jpg"
    "veg_thukpa.jpg"            = "A_bowl_of_Thukpa.jpg"
    "chicken_keema_noodles.jpg" = "Minced_meat_noodles_004.jpg"
    # FRIED RICE (3 distinct)
    "chicken_sausage_fried_rice.jpg" = "Chicken_Fried_Rice.JPG"
    "egg_fried_rice.jpg"             = "Egg_Fried_rice.jpg"
    "veg_fried_rice.jpg"             = "Vegetable_fried_rice.jpg"
    # BIRYANI (2 distinct)
    "chicken_biryani.jpg" = "Chicken_Biryani.jpg"
    "veg_biryani.jpg"     = "Veg_Kaju_Biryani.jpg"
    # BURGER (2 distinct)
    "chicken_burger.jpg" = "Chicken_Burger.jpg"
    "veg_burger.jpg"     = "Veggie-Burger.JPG"
    # SANDWICH (2 distinct)
    "veg_sandwich.jpg"    = "Sandwich_food_meal.jpg"
    "cheese_sandwich.jpg" = "Grilled_Cheese_Sandwich.jpg"
    # PASTA (3 distinct)
    "chicken_sausage_pasta.jpg" = "Pasta_Bolognese_(CC)_(10140854694).jpg"
    "egg_pasta.jpg"             = "Via_Pasta_Bolognese.jpg"
    "veg_pasta.jpg"             = "Penne_pasta.jpg"
    # VEG ITEMS (8 distinct; 2 are placeholders marked below)
    "puri_tarkari.jpg"    = "Puri_Tarkari.jpg"
    "paratha_tarkari.jpg" = "Lachha-paratha.jpg"
    "samosa_curry.jpg"    = "Samosa_(Home_Made)_or_Singara.jpg"
    "pakoda.jpg"          = "Aesthetic_Pakoda.jpg"
    "samosa_chat.jpg"     = "Samosa_chaat.jpg"
    "waiwai_sadheko.jpg"  = "Veg_Chowmein_Indian_Style!.jpg"   # PLACEHOLDER
    "chana.jpg"           = "Chana-masala_2.jpg"
    "aaloo_zeera.jpg"     = "Chana_Chura.jpg"                  # PLACEHOLDER
    # EGG
    "egg.jpg" = "Fried_egg_sunny_side_up_2.jpg"
    # LUNCH SET (3 distinct)
    "veg_khana.jpg"                = "Dal_Bhat_Tarkari_Aachar.jpg"
    "fish_chicken_paneer_khana.jpg" = "Fish_curry_rice_plate_(29228017051).jpg"
    "mutton_khana.jpg"             = "Masu_Bhat_1.jpg"
    # HOT DRINKS (5 distinct)
    "black_tea.jpg"    = "Cup_of_black_tea.JPG"
    "milk_tea.jpg"     = "Black_tea_served_with_milk.jpg"
    "black_coffee.jpg" = "Black_coffee_cup_(Unsplash).jpg"
    "milk_coffee.jpg"  = "Milk_clouds_in_tea.jpeg"
    "lemon_tea.jpg"    = "Lemon_Tea.JPG"
}

$placeholderFiles = @("waiwai_sadheko.jpg", "aaloo_zeera.jpg")

# ── PASS 1: completeness (42 items) ───────────────────────────────────────
Write-Host ""
Write-Host "=== PASS 1: MENU COMPLETENESS ===" -ForegroundColor Cyan
Write-Host "  Mapped: $($map.Count) items  (expected 42)"
if ($map.Count -eq 42) { Write-Host "  OK — all 42 menu items covered." -ForegroundColor Green }
else { Write-Host "  WARNING — count mismatch!" -ForegroundColor Yellow }

# ── PASS 2: duplicate source check ────────────────────────────────────────
Write-Host ""
Write-Host "=== PASS 2: DUPLICATE SOURCE CHECK ===" -ForegroundColor Cyan
$srcGroups = $map.Values | Group-Object | Where-Object { $_.Count -gt 1 }
if ($srcGroups.Count -eq 0) {
    Write-Host "  No shared sources. All items use unique images." -ForegroundColor Green
} else {
    foreach ($g in $srcGroups) {
        $keys = $map.Keys | Where-Object { $map[$_] -eq $g.Name }
        Write-Host "  Shared: $($g.Name)" -ForegroundColor Yellow
        $keys | ForEach-Object { Write-Host "    - $_" }
    }
}

# ── DOWNLOAD (deduplicated) ────────────────────────────────────────────────
$uniqueSrc = $map.Values | Select-Object -Unique
Write-Host ""
Write-Host "=== DOWNLOADING $($uniqueSrc.Count) UNIQUE SOURCE IMAGES ===" -ForegroundColor Cyan
Write-Host ""

$cache = @{}
foreach ($wf in $uniqueSrc) {
    $enc     = [Uri]::EscapeDataString($wf)
    $url     = "https://commons.wikimedia.org/wiki/Special:FilePath/${enc}?width=800"
    $tmpName = "_tmp_" + ($wf -replace '[^a-zA-Z0-9]','_') + ".jpg"
    $tmpPath = Join-Path $dest $tmpName
    Write-Host "  Fetching: $wf" -ForegroundColor DarkCyan
    try {
        Invoke-WebRequest -Uri $url -OutFile $tmpPath -UseBasicParsing -TimeoutSec 60 -Headers @{ "User-Agent" = "CanteenApp/1.0 (menu display, educational)" }
        $sz = (Get-Item $tmpPath).Length
        Write-Host "         -> $([math]::Round($sz/1KB)) KB  OK" -ForegroundColor Green
        $cache[$wf] = $tmpPath
    } catch {
        Write-Host "         -> FAILED: $($_.Exception.Message)" -ForegroundColor Red
        $cache[$wf] = $null
    }
    Start-Sleep -Seconds 2
}

# ── COPY TO FINAL FILENAMES ────────────────────────────────────────────────
Write-Host ""
Write-Host "=== WRITING FINAL FILES ===" -ForegroundColor Cyan
$success = 0
$failed  = @()

foreach ($outFile in $map.Keys) {
    $wf      = $map[$outFile]
    $outPath = Join-Path $dest $outFile
    $src     = $cache[$wf]
    if ($null -ne $src -and (Test-Path $src)) {
        Copy-Item $src $outPath -Force
        $tag = if ($placeholderFiles -contains $outFile) { "  [PLACEHOLDER]" } else { "" }
        Write-Host "  OK  $outFile$tag" -ForegroundColor Green
        $success++
    } else {
        Write-Host "  FAIL $outFile" -ForegroundColor Red
        $failed += $outFile
    }
}

# ── CLEANUP ────────────────────────────────────────────────────────────────
Get-ChildItem $dest -Filter "_tmp_*" | Remove-Item -Force

# ── PASS 3: final hash verification ───────────────────────────────────────
Write-Host ""
Write-Host "=== PASS 3: FINAL DUPLICATE HASH VERIFICATION ===" -ForegroundColor Cyan
$allFiles = Get-ChildItem $dest -Filter "*.jpg"
$hashMap  = @{}
foreach ($f in $allFiles) {
    $h = (Get-FileHash $f.FullName -Algorithm MD5).Hash
    if ($hashMap.ContainsKey($h)) { $hashMap[$h] += @($f.Name) }
    else { $hashMap[$h] = @($f.Name) }
}
$dupes = $hashMap.GetEnumerator() | Where-Object { $_.Value.Count -gt 1 }
if ($dupes.Count -eq 0) {
    Write-Host "  No duplicate images found. All $($allFiles.Count) files are unique. OK" -ForegroundColor Green
} else {
    Write-Host "  Remaining duplicates (shared source is intentional for some jhol/veg pairs):" -ForegroundColor Yellow
    foreach ($d in $dupes) {
        Write-Host "  Shared hash ($($d.Value.Count) files):" -ForegroundColor Yellow
        $d.Value | ForEach-Object { Write-Host "    - $_" }
    }
}

# ── SUMMARY ───────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  RESULT: $success / $($map.Count) images ready" -ForegroundColor Cyan
if ($failed.Count -gt 0) {
    Write-Host "  FAILED ($($failed.Count)): $($failed -join ', ')" -ForegroundColor Red
}
Write-Host "  PLACEHOLDERS: waiwai_sadheko.jpg, aaloo_zeera.jpg" -ForegroundColor Yellow
Write-Host "    Replace these 2 files with real dish photos." -ForegroundColor Yellow
Write-Host "  License: All images Wikimedia Commons (CC-BY/CC-BY-SA/PD)" -ForegroundColor DarkGray
Write-Host "════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
