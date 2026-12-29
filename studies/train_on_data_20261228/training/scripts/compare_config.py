"""Exit 1 unless the new config equals the 14 Dec one after replacing the folder and file name. python compare_config.py OLD NEW"""
import sys, yaml
old, new = (open(p).read() for p in sys.argv[1:])
old = old.replace('work/full_20261214', 'work/data_training_20261229').replace('cms_full_20261214.yaml', 'cms_data_20261229.yaml')
same = yaml.safe_load(old) == yaml.safe_load(new)
print('config: all settings equal to 14 Dec, only paths differ' if same else 'config: DIFFERENT SETTINGS')
sys.exit(not same)
