from __future__ import annotations
import argparse, json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--config',required=True); ap.add_argument('--dry-run',action='store_true'); args=ap.parse_args()
    import yaml
    cfg=yaml.safe_load(Path(args.config).read_text())
    required=['base_model','output_dir','data','qlora']; missing=[k for k in required if k not in cfg]
    if missing: raise SystemExit(f'Missing config keys: {missing}')
    summary={"run_name":cfg.get('run_name'),"base_model":cfg['base_model'],"output_dir":cfg['output_dir'],"qlora":cfg['qlora'].get('enabled',False),"train_file":cfg['data']['train_file']}
    from prepare_dataset import normalize
    groups=[]
    for name in ('train','validation','test'):
        rows=[normalize(json.loads(line),i) for i,line in enumerate(Path(cfg['data'][name+'_file']).read_text().splitlines()) if line.strip()]
        if not rows: raise SystemExit('Empty '+name+' split')
        groups.append({str(r['group_id']) for r in rows})
    if any(groups[i]&groups[j] for i in range(3) for j in range(i+1,3)): raise SystemExit('Dataset group leakage')
    summary['data_validation']='nonempty validated messages; no group overlap'
    if args.dry_run:
        print(json.dumps({"status":"DRY_RUN_OK",**summary},indent=2)); return
    try:
        from datasets import load_dataset
        from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
        from peft import LoraConfig
        from trl import SFTTrainer, SFTConfig
        import torch
    except ImportError as exc:
        raise SystemExit('Install ml/requirements.txt inside a GPU training environment before running training.') from exc
    if not torch.cuda.is_available(): raise SystemExit('QLoRA training requires a supported CUDA GPU; the application itself runs without one.')
    q=cfg['qlora']; quant=None
    if q.get('enabled') and q.get('load_in_4bit'):
        quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type=q.get('bnb_4bit_quant_type','nf4'),bnb_4bit_use_double_quant=q.get('bnb_4bit_use_double_quant',True),bnb_4bit_compute_dtype=torch.bfloat16)
    tokenizer=AutoTokenizer.from_pretrained(cfg['base_model'],use_fast=True)
    model=AutoModelForCausalLM.from_pretrained(cfg['base_model'],quantization_config=quant,device_map='auto')
    peft=LoraConfig(r=q.get('lora_r',32),lora_alpha=q.get('lora_alpha',64),lora_dropout=q.get('lora_dropout',.05),target_modules=q.get('target_modules'),task_type='CAUSAL_LM')
    files={"train":cfg['data']['train_file'],"validation":cfg['data']['validation_file']}; ds=load_dataset('json',data_files=files)
    def fmt(ex): return tokenizer.apply_chat_template(ex['messages'],tokenize=False,add_generation_prompt=False)
    tr=cfg['train']; args2=SFTConfig(max_length=cfg.get('max_seq_length',4096),output_dir=cfg['output_dir'],num_train_epochs=tr['epochs'],learning_rate=tr['learning_rate'],per_device_train_batch_size=tr['per_device_batch_size'],gradient_accumulation_steps=tr['gradient_accumulation_steps'],warmup_ratio=tr['warmup_ratio'],weight_decay=tr['weight_decay'],logging_steps=tr['logging_steps'],save_steps=tr['save_steps'],eval_steps=tr['eval_steps'],eval_strategy='steps',bf16=tr.get('bf16',True),report_to='none')
    trainer=SFTTrainer(model=model,args=args2,train_dataset=ds['train'],eval_dataset=ds['validation'],processing_class=tokenizer,peft_config=peft,formatting_func=fmt)
    trainer.train(); trainer.save_model(cfg['output_dir']); tokenizer.save_pretrained(cfg['output_dir'])
if __name__=='__main__': main()
