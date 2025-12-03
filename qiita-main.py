import torch
import torchvision
from torch import nn
from torch.utils.data import DataLoader
from matplotlib import pyplot as plt

# Check for MPS (Apple Silicon) first, then CUDA, then CPU
if torch.backends.mps.is_available():
    device = "mps"
elif torch.cuda.is_available():
    device = "cuda"
else:
    device = "cpu"

print(f'Using device: {device}')

# pipe = pipe.to(device) # pipe is not defined yet

dataset = torchvision.datasets.MNIST(root="./data", train=True, download=True, transform=torchvision.transforms.ToTensor())

target_values = [1, 8, 4]

target_images = []

for data in dataset:
    if data[1] in target_values:
        target_images.append(data)

train_dataroader = DataLoader(target_images, batch_size=8, shuffle=True)


def corrupt(x, amount):
    """
    x : 入力する画像（複数）, x.shape = torch.Size([batch_size, 1, 28, 28])
    amount : 各画像にどれだけノイズを入れるかの比率を入れたndarray, 0->そのまま, 1->ノイズ
    """
    noise = torch.rand_like(x)
    amount = amount.view(-1, 1, 1, 1)
    return x*(1-amount) + noise*amount

# Fetch a batch of data to define x
x, y = next(iter(train_dataroader))

amount = torch.linspace(0, 1, x.shape[0])

noised_x = corrupt(x, amount)

_, axs = plt.subplots(2, 1, figsize=(12, 5))
axs[0].set_title('Input data')
axs[0].imshow(torchvision.utils.make_grid(x)[0], cmap='Grays')
axs[1].set_title('Corrupted data (--amount increases -->)')
axs[1].imshow(torchvision.utils.make_grid(noised_x)[0], cmap='Grays')
plt.show()

class BasicUnet(nn.Module):
    def __init__(self, in_channels=1, out_channels=1):
        super().__init__()

        self.down_layer1 = nn.Conv2d(in_channels, 32, kernel_size=5, padding=2)
        