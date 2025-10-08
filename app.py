from collections import defaultdict
import logging
import os
import re
import subprocess
import csv
import sys
import filecmp

def find_rule(path):
    for pattern, dir_dst in RULES:
        m = re.match(pattern, path)
        if m:
            for i, capture in enumerate(m.groups()):
                dir_dst = dir_dst.replace(f'({i + 1})', capture)
            return dir_dst
    return None

def ignore_dir(path):
    for pattern in DIRS_TO_IGNORE:
        m = re.match(pattern, path)
        if m: return True
    return False

def traverse(src_root_dir, dst_root_dir):
    ds = dict()
    total_files = 0

    # Parcours du dossier
    for src_dir, _, src_files in os.walk(src_root_dir):
        if not src_files: continue
        src_dir = os.path.relpath(src_dir, src_root_dir)
        if ignore_dir(src_dir): continue
        dst_dir = find_rule(src_dir)
        if dst_dir is None:
            logging.warning(f'Le contenu du dossier ne sera pas déplacé: [CHEMIN DU DOSSIER]={src_dir}')
            continue
        if dst_dir not in ds: ds[dst_dir] = (set(), defaultdict(set))
        dst_files_to_compare, src_files_to_copy = ds[dst_dir]
        if not dst_files_to_compare and os.path.isdir(os.path.join(dst_root_dir, dst_dir)):
            for dst_file in os.listdir(os.path.join(dst_root_dir, dst_dir)):
                if os.path.isfile(os.path.join(dst_root_dir, dst_dir, dst_file)): dst_files_to_compare.add(dst_file)
        for src_file in src_files: src_files_to_copy[src_file].add(src_dir)
        total_files += len(src_files)

    logging.info(f'Compteurs: [NOMBRE TOTAL DE FICHIERS]={total_files}')

    for dst_dir, (dst_files_to_compare, src_files_to_copy) in ds.items():
        for src_file, src_dirs in src_files_to_copy.items():
            if src_file in dst_files_to_compare:
                nb = 1
                for src_dir in src_dirs:
                    unique = True
                    for dst_file in dst_files_to_compare:
                        if filecmp.cmp(os.path.join(src_root_dir, src_dir, src_file), os.path.join(dst_root_dir, dst_dir, dst_file)):
                            unique = False
                            break
                    if unique:
                        # renommer src_file (nb)
                        # copie
                        nb += 1
            else:
                nb = 0
                for src_dir in src_dirs:
                    unique = True
                    for dst_file in dst_files_to_compare:
                        if filecmp.cmp(os.path.join(src_root_dir, src_dir, src_file), os.path.join(dst_root_dir, dst_dir, dst_file)):
                            unique = False
                            break
                    if unique:
                        if nb == 0:
                            # copie sans renommage
                            pass
                        else:
                            # renommer src_file (nb)
                            # copie
                            pass
                        nb += 1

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