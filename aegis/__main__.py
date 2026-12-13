"""Offline terminal interface for AEGIS — no network or third-party dependencies."""
import argparse
import sqlite3
import sys
from pathlib import Path
from .library import DB_DEFAULT, DEMO, exclusive, initialize, search, read


def main():
    p = argparse.ArgumentParser(description='AEGIS — biblioteca local offline para Raspberry Pi 2')
    p.add_argument('--db', default=str(DB_DEFAULT), help='Caminho do banco SQLite local')
    sub = p.add_subparsers(dest='command', required=True)
    boot = sub.add_parser('init', help='Importa o catálogo de demonstração')
    boot.add_argument('--source', default=str(DEMO))
    q = sub.add_parser('search', help='Busca em documentos armazenados')
    q.add_argument('query')
    r = sub.add_parser('read', help='Lê documento armazenado')
    r.add_argument('id')
    args = p.parse_args()
    try:
        execute(args, p)
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
        p.error(f"Acervo indisponível ({error}). Verifique o catálogo ou restaure um backup com --restore.")


def execute(args, p):
    if args.command == 'init':
        if sys.platform.startswith('linux'):
            with exclusive(Path(args.db).resolve().with_suffix('.lock')):
                count = initialize(args.db, args.source)
        else:
            count = initialize(args.db, args.source)
        print('Documentos importados:', count)
    elif args.command == 'search':
        if not Path(args.db).exists():
            p.error('Banco não encontrado; execute init primeiro.')
        hits = search(args.db, args.query)
        for item in hits:
            print('{id} | {title} | {category} | {reviewed}'.format(**item))
        if not hits:
            print('Nenhum resultado.')
    elif args.command == 'read':
        if not Path(args.db).exists():
            p.error('Banco não encontrado; execute init primeiro.')
        doc = read(args.db, args.id)
        if not doc:
            p.error('Documento não encontrado.')
        print('{title}\nCategoria: {category}\nOrigem: {source}\nRevisão: {reviewed}\n\n{body}'.format(**doc))

if __name__ == '__main__':
    main()
