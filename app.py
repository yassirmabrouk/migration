import logging
import os
import re
import subprocess
import csv
import sys

def find_rule(path):
    for pattern, rule in RULES:
        m = re.match(pattern, path)
        if m:
            for i, capture in enumerate(m.groups()):
                rule = rule.replace(f'({i + 1})', capture)
            return rule
    return None

def ignore_dir(path):
    for pattern in DIRS_TO_IGNORE:
        m = re.match(pattern, path)
        if m: return True
    return False

def traverse(dir_src_path, dir_dst_path):
    delete_dir(dir_dst_path)
    ds = dict()

    total_files = 0

    # Parcours du dossier
    for root, _, files in os.walk(dir_src_path):
        if not files: continue
        root = os.path.relpath(root, dir_src_path)
        if ignore_dir(root): continue
        rule = find_rule(root)
        if rule is None:
            logging.warning(f'Contenu du dossier non déplacé: [CHEMIN]={root}')
            continue
        if rule not in ds: ds[rule] = (set(), set())
        ruled_dirs, ruled_files = ds[rule]
        ruled_dirs.add(root)
        for file in files:
            if file in ruled_files:
                left, right = os.path.splitext(file)
                nb = 1
                while (new_file:=f'{left} ({nb}){right}') in ruled_files: nb += 1
                ruled_files.add(new_file)
                copy_file(os.path.join(dir_src_path, root), '.tmp', file)
                rename_file(os.path.join('.tmp', file), new_file)
                copy_file('.tmp', os.path.join(dir_dst_path, rule), new_file)
                delete_dir('.tmp')
            else:
                ruled_files.add(file)
        total_files += len(files)

    logging.info(f'Compteurs: [NOMBRE TOTAL DE FICHIERS]={total_files}')

    # Parcours de la structure de données
    for rule, (ruled_dirs, _) in ds.items():
        for ruled_dir in ruled_dirs:
            copy_files(os.path.join(dir_src_path, ruled_dir), os.path.join(dir_dst_path, rule))

def rename_file(path, new_name):
    logging.warning(f'Renommage fichier: [CHEMIN]={path}, [NOUVEAU NOM]={new_name}')
    subprocess.run(['cmd.exe', '/C', 'ren', path, new_name], stdout=subprocess.DEVNULL)

def copy_files(src, dst):
    subprocess.run(['robocopy.exe', src, dst], stdout=subprocess.DEVNULL)

def copy_file(src, dst, name):
    subprocess.run(['robocopy.exe', src, dst, name], stdout=subprocess.DEVNULL)

def delete_dir(path):
    subprocess.run(['robocopy.exe', 'EMPTY_DIR', path, '/PURGE'], stdout=subprocess.DEVNULL)
    subprocess.run(['cmd.exe', '/C', 'rd', '/S', '/Q', path])

logging.basicConfig(filename='app.log', format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO, encoding='utf8')

def get_rules():
    rules = []
    with open('rules.csv', encoding='utf8') as file:
        reader = csv.reader(file, delimiter=';')
        for regex, rule in reader:
            rules.append((regex, rule))
    return rules

RULES = get_rules()

DIRS_TO_IGNORE = [
    r'.+\\src$',
    r'.+\\src\\.+',
]

try:
    traverse(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))
except:
    logging.exception('Exception thrown')