import json

import mlx.core as mx
import numpy as np
import rustymimi
import sentencepiece
from huggingface_hub import hf_hub_download
from moshi_mlx import models, utils

REPO = "kyutai/stt-1b-en_fr-candle"
BLOCK = 1920
SILENCE = np.zeros((BLOCK, 1), dtype=np.float32)


class Ear:
    def __init__(self):
        cfg_dict = json.load(open(hf_hub_download(REPO, "config.json")))
        mimi_weights = hf_hub_download(REPO, cfg_dict["mimi_name"])
        weights = hf_hub_download(REPO, cfg_dict.get("moshi_name", "model.safetensors"))
        self.tokens = sentencepiece.SentencePieceProcessor(hf_hub_download(REPO, cfg_dict["tokenizer_name"]))
        self.cfg = models.LmConfig.from_config_dict(cfg_dict)
        model = models.Lm(self.cfg)
        model.set_dtype(mx.bfloat16)
        model.load_pytorch_weights(weights, self.cfg, strict=True)
        self.mimi = rustymimi.Tokenizer(mimi_weights, num_codebooks=max(self.cfg.generated_codebooks, self.cfg.other_codebooks))
        model.warmup()
        self.gen = models.LmGen(model=model, max_steps=45000, text_sampler=utils.Sampler(top_k=25, temp=0),
                                audio_sampler=utils.Sampler(top_k=250, temp=0.8), check=False)
        self.vad = 0.0

    def step(self, block: np.ndarray) -> tuple[str | None, float]:
        pcm = block[None, :, 0]
        codes = mx.array(self.mimi.encode_step(pcm[None, 0:1])).transpose(0, 2, 1)[:, :, :self.cfg.other_codebooks]
        token, heads = self.gen.step_with_extra_heads(codes[0])
        if heads:
            self.vad = heads[2][0, 0, 0].item()
        token = token[0].item()
        self.gen.last_audio_tokens()
        if token in (0, 3):
            return None, self.vad
        return self.tokens.id_to_piece(token).replace("▁", " "), self.vad
