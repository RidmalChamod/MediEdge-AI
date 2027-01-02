# Stand-in for the third-party medical AI (decision 0007, Phase 4 task 8, #109). It is not a medical AI: an untrained
# ResNet-50 with made-up patient data, only to measure times.
FROM pytorch/pytorch:2.14.1-cuda13.2-cudnn9-runtime
WORKDIR /app
RUN python -c "import torch, torchvision; torch.manual_seed(0); torch.save(torchvision.models.resnet50(weights=None).state_dict(), 'model.pt')"
COPY server.py .
CMD ["python", "-u", "server.py"]
