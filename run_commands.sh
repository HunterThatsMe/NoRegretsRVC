#!/usr/bin/env bash
# Manual Applio 3.7.2 commands that match the NoRegretsRVC WebUI defaults.
# Run them in a Kaggle terminal after the notebook's setup cell, from /kaggle/working/program_ml.
# Change MODEL and DATASET first. GPU 0-1 uses both T4s; use 0 on a single GPU.
set -euo pipefail

cd /kaggle/working/program_ml
PY=/kaggle/.venv/bin/python
MODEL="MyVoice"
DATASET="/kaggle/input/my-dataset"
PRE_DIR="rvc/models/pretraineds/custom/Legacy_Core_1.5_V2/32k"

# 1. Preprocess the dataset
$PY core.py preprocess --model-name "$MODEL" --dataset-path "$DATASET" \
  --sample-rate 32000 --cpu-cores 4 --cut-preprocess Automatic \
  --chunk-len 3.0 --overlap-len 0.3 --normalization-mode none

# 2. Extract pitch (RMVPE) and features (ContentVec)
$PY core.py extract --model-name "$MODEL" --f0-method rmvpe --embedder-model contentvec \
  --sample-rate 32000 --gpu 0-1 --cpu-cores 4 --include-mutes 2

# 3. Download the Legacy Core 1.5 V2 pretrained pair (skipped when already present)
mkdir -p "$PRE_DIR"
[ -s "$PRE_DIR/G_LegacyCore1.5v2.pth" ] || curl -fL "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/G_LegacyCore1.5v2.pth" -o "$PRE_DIR/G_LegacyCore1.5v2.pth"
[ -s "$PRE_DIR/D_LegacyCore1.5v2.pth" ] || curl -fL "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/D_LegacyCore1.5v2.pth" -o "$PRE_DIR/D_LegacyCore1.5v2.pth"

# 4. Train (fp16 comes from the WebUI Settings tab, saved in .nr_state/applio_config.json)
APPLIO_CONFIG_FILE="$PWD/.nr_state/applio_config.json" $PY core.py train --model-name "$MODEL" \
  --vocoder HiFi-GAN --sample-rate 32000 --total-epoch 200 --save-every-epoch 5 --batch-size 2 \
  --gpu 0-1 --index-algorithm Auto --save-only-latest \
  --custom-pretrained --g-pretrained-path "$PRE_DIR/G_LegacyCore1.5v2.pth" --d-pretrained-path "$PRE_DIR/D_LegacyCore1.5v2.pth"

# 5. Rebuild the index if needed (training already builds one)
$PY core.py index --model-name "$MODEL" --index-algorithm Auto
