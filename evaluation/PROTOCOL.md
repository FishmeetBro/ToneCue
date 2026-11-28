# Frozen single-model protocol

24 actors x 7 classes = 168 independent original speech files. Seed 5772, actor numeric order 1–24, classes neutral/happy/sad/angry/fearful/disgusted/surprised, ZIP candidates lexicographic, Python random.Random.choice called once per actor/class. Dataset disgust maps semantically to model disgusted; calm excluded. Manifest saved before model loading or inference; its hash stored in environment.json.

Weights, CPU execution and heuristic fixed. No denoising, training, threshold tuning or heuristic-vs-automatic comparison. Metrics use raw model top-1, never manual corrections or review labels. Other/unknown/errors count as incorrect. Seven-class macro F1 uses each specified truth class; the confusion matrix includes all observed output classes. Report sample count and failures explicitly. Actor-cluster bootstrap resamples the 24 actors with replacement (seed 5772, 10000 replicates). Intervals describe sensitivity to actor sampling, not a proof of population generalization.

Loading time measures AutoModel construction after imports/hash computation. Inference time measures generate() only; resampling separate; first sample includes any lazy initialization. RTF = inference seconds / original duration. No repeated run treated as extra independent data.

Pretraining overlap not excluded. Acted North American English cannot validate Chinese outdoor narration. Scores are not calibrated probabilities. Review rule (<0.55 top score, <0.15 margin, other/unknown) remains an unvalidated heuristic.

Data: https://zenodo.org/records/1188976 ; Audio_Speech_Actors_01-24.zip ; CC BY-NC-SA 4.0.
