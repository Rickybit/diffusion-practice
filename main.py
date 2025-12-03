import torch
from diffusers import StableDiffusionPipeline

def generate_image():
    # 1. デバイスの自動判定
    # NVIDIA GPU (cuda), Mac (mps), それ以外 (cpu) を判定します
    if torch.cuda.is_available():
        device = "cuda"
        dtype = torch.float16 # GPUなら半精度で高速化・省メモリ
    elif torch.backends.mps.is_available():
        device = "mps"
        dtype = torch.float16 # MacのMetal Performance Shaders
    else:
        device = "cpu"
        dtype = torch.float32 # CPUはfloat32が無難

    print(f"Using device: {device}")

    # 2. モデルのロード
    # Hugging Face Hubから学習済みモデルをダウンロードしてきます
    model_id = "runwayml/stable-diffusion-v1-5"
    
    print("Loading model... (初回はダウンロードに数GBかかります)")
    pipe = StableDiffusionPipeline.from_pretrained(
        model_id, 
        torch_dtype=dtype,
        use_safetensors=True # セキュリティと速度のためにsafetensors形式を使用
    )
    
    # パイプラインを計算デバイスへ移動
    pipe = pipe.to(device)

    # Mac (MPS) 用のメモリ最適化
    if device == "mps":
        pipe.enable_attention_slicing()

    # 3. 画像生成の実行
    prompt = "A futuristic city with flying cars, cyberpunk style, high quality"
    
    # 推論実行 (ここがDiffusion Process)
    print(f"Generating image for prompt: '{prompt}'")
    image = pipe(prompt).images[0]

    # 4. 保存
    output_filename = "output.png"
    image.save(output_filename)
    print(f"Saved to {output_filename}")

if __name__ == "__main__":
    generate_image()