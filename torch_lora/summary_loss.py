# Loss on the summary tokens only, for one padded batch, and the loss over all check batches.
import torch
import torch.nn.functional as F

from examples import pad_batch


def summary_mask(answer_starts, lengths, first_target, last_target):
    # Target j is token j + 1, so summary targets run from answer_start - 1 up to the last real token.
    positions = torch.arange(first_target, last_target, device=answer_starts.device)
    after_prompt = positions[None, :] >= (answer_starts[:, None] - 1)
    before_padding = positions[None, :] < (lengths[:, None] - 1)
    return after_prompt & before_padding


def batch_loss(model, batch, pad_token_id, device, keep_only_summary=True):
    tokens, answer_starts, lengths = pad_batch(batch, pad_token_id, device)
    inputs = tokens[:, :-1]
    targets = tokens[:, 1:]
    target_count = targets.shape[1]

    # Only score positions from the earliest summary start, which skips most of the large vocabulary work.
    first_target = int(answer_starts.min().item()) - 1 if keep_only_summary else 0
    kept = target_count - first_target
    logits = model(input_ids=inputs, logits_to_keep=kept, use_cache=False).logits.float()

    kept_targets = targets[:, first_target:]
    mask = summary_mask(answer_starts, lengths, first_target, target_count)
    losses = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), kept_targets.reshape(-1), reduction="none")
    losses = losses.reshape(kept_targets.shape)
    token_count = mask.sum()
    mean_loss = (losses * mask).sum() / token_count
    return mean_loss, int(token_count.item())


@torch.no_grad()
def check_loss(model, batches, pad_token_id, device):
    model.eval()
    loss_total = 0.0
    token_total = 0
    for batch in batches:
        loss, tokens = batch_loss(model, batch, pad_token_id, device)
        loss_total += loss.item() * tokens
        token_total += tokens
    model.train()
    return loss_total / token_total
