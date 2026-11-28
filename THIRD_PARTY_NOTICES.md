# Sources and third-party notices

- Initial implementation: the existing local speech_tagger prototype; reused and extended for ToneCue. No new recognition architecture or model training is claimed.
- Pretrained model: emotion2vec_plus_base, https://huggingface.co/emotion2vec/emotion2vec_plus_base . Weights are excluded; obtain them under publisher terms. Model terms are distinct from software licenses. Retained model hashes are in evaluation/environment.json.
- Model integration: FunASR (https://github.com/modelscope/FunASR), ModelScope, PyTorch and torchaudio; use their respective licenses, including any separate model agreement. See https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE .
- Signal processing and application dependencies: NumPy, SciPy, SoundFile, Flask, Matplotlib and Requests; each retains its own license. This project does not relicense those components.
- Evaluation data: Steven R. Livingstone and Frank A. Russo, RAVDESS, https://zenodo.org/records/1188976 , Audio_Speech_Actors_01-24.zip. CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/ . Data paper DOI: 10.1371/journal.pone.0196391. Raw audio and archive are not included. Download and use them under the source license.
- Constructed demonstration: three actor-01 recordings from the frozen manifest, converted to a mono 16 kHz track and separated by silence; source IDs, hashes and placement times are retained in evaluation/demo/source_mapping.json. The audio is not included. It is a function-test derivative, not an additional evaluation sample.
- Result figures and statistics derive from retained local predictions. UI screenshots show the constructed public-data demonstration.

This repository does not assign a new open-source license to third-party resources. No separate open-source grant is supplied for project-authored code at this stage; obtain permission before redistribution beyond applicable rights. Course reports, research-paper PDFs and all report source/backup material are deliberately excluded.
