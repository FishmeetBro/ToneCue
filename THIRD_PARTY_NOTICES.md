# Third-party resources and provenance

## Application foundation and dependencies

ToneCue extends the existing speech_tagger application foundation with whole-segment acoustic tracks, visualization, robustness checks and a reproducible recognition benchmark. No new recognition architecture or model training is claimed.

The application uses FunASR, ModelScope, PyTorch, torchaudio, NumPy, SciPy, SoundFile and Flask. Optional benchmark tooling uses Matplotlib and Requests. Each component retains its own license.

## Pretrained model

Model: [emotion2vec_plus_base](https://huggingface.co/emotion2vec/emotion2vec_plus_base), supplied by its publishers. Weights are not included; obtain full model resources under publisher terms. Model terms are distinct from the surrounding software licenses; see the publisher card and the [FunASR model agreement](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE). Resource hashes used for the saved benchmark are in `evaluation/environment.json`.

## Evaluation data and derivatives

RAVDESS is credited to **Steven R. Livingstone and Frank A. Russo**. Source: https://zenodo.org/records/1188976 . Dataset identifier: DOI 10.1371/journal.pone.0196391. The selected archive is `Audio_Speech_Actors_01-24.zip`.

The data license is [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Preserve attribution, source and license links, indicate modifications, observe the noncommercial condition, and distribute adaptations under the same license as required. Raw audio and the complete archive are not included.

The constructed demonstration uses the first three actor-01 files in the frozen manifest. Processing converts them to mono 16 kHz and inserts silence; IDs, hashes and placement times are recorded in `evaluation/demo/source_mapping.json`. This is a functional-test derivative, not an additional benchmark sample. Audio is not included. Result figures and statistics derive from the retained predictions.

## Published evidence

Benchmark predictions and numerical results are retained unchanged. Absolute machine-specific paths in published environment and test records are normalized for portability; these edited records are marked accordingly. Previous interface screenshots are omitted from this version. Saved browser checks describe the recorded historical run, not a newly executed check of every later interface revision.

Development tooling included AI assistance for implementation, verification, analysis and documentation. Saved recognition results originate from executed model outputs rather than generated replacement values.

## Project-authored material

No separate open-source license has been assigned to project-authored code at this stage. Public repository access does not by itself supply a general redistribution license. Third-party model, data and dependency terms remain separate and are not relicensed by this repository.
