"""Optional local PyTorch workload for real GPU telemetry experiments."""
import argparse
import time


def main():
    p=argparse.ArgumentParser(); p.add_argument('--device',default='cuda:0'); p.add_argument('--steps',type=int,default=100); p.add_argument('--width',type=int,default=2048); p.add_argument('--batch',type=int,default=256); a=p.parse_args()
    import torch
    torch.manual_seed(42)
    device=torch.device(a.device)
    model=torch.nn.Sequential(torch.nn.Linear(a.width,a.width),torch.nn.ReLU(),torch.nn.Linear(a.width,a.width)).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=1e-3)
    x=torch.randn(a.batch,a.width,device=device); target=torch.randn_like(x)
    if device.type=='cuda': torch.cuda.synchronize(device)
    start=time.monotonic()
    for _ in range(a.steps):
        optimizer.zero_grad(set_to_none=True); loss=torch.nn.functional.mse_loss(model(x),target); loss.backward(); optimizer.step()
    if device.type=='cuda': torch.cuda.synchronize(device)
    print({'training_seconds':time.monotonic()-start,'loss':float(loss.detach().cpu())})

if __name__=='__main__': main()
