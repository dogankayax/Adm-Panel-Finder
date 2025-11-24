#!/usr/bin/env python3
"""
Admin-Panel-Finder
Gelişmiş, çok iş parçacıklı (multithread) yönetici paneli bulucu.
Türkçe arayüz ve açıklamalar içerir. Hedef URL'leri `wordlist.txt` içinden okunur
ve/veya komut satırından verilebilir.

Kullanım örneği (CLI):
  python main.py -d example.com -w wordlist.txt -t 30 -o results.txt

Bu dosyada ana mantık bulunur; basit ve taşınabilir olacak şekilde yazıldı.
"""

import argparse
import os
import sys
import threading
import time
import queue
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from colorama import init, Fore, Style

init(autoreset=True)

DEFAULT_WORDLIST = os.path.join(os.path.dirname(__file__), 'wordlist.txt')


def load_wordlist(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        lines = [l.strip() for l in f if l.strip() and not l.strip().startswith('#')]
    return lines


def normalize_domain(domain):
    domain = domain.strip()
    if not domain:
        return None
    if not domain.startswith('http'):
        domain = 'http://' + domain
    return domain.rstrip('/')


def is_likely_admin_page(text):
    # Basit içerik testi: login formu, parola alanı, admin kelimeleri
    try:
        txt = text.lower()
    except Exception:
        txt = ''
    keywords = ['admin', 'giriş', 'login', 'parola', 'şifre', 'username', 'password', 'wp-login', 'panel']
    score = sum(1 for k in keywords if k in txt)
    return score >= 1


def probe_url(url, timeout=8, headers=None, allow_redirects=True):
    headers = headers or {}
    try:
        # İlk önce HEAD isteği deneyelim
        r = requests.head(url, headers=headers, timeout=timeout, allow_redirects=allow_redirects)
        status = r.status_code
        if status == 200:
            # GET ile içeriği kontrol et
            r2 = requests.get(url, headers=headers, timeout=timeout, allow_redirects=allow_redirects)
            html = r2.text or ''
            return (True, status, html)
        elif status in (301, 302) and r.headers.get('location'):
            return (True, status, '')
        elif status in (401, 403):
            return (True, status, '')
        else:
            return (False, status, '')
    except requests.exceptions.RequestException as e:
        return (False, None, str(e))


def worker(domain, path, headers, timeout):
    url = f"{domain}/{path.lstrip('/')}"
    ok, status, content = probe_url(url, timeout=timeout, headers=headers)
    if ok:
        hint = ''
        if isinstance(content, str) and content:
            hint = ' (içerik analizi: %s)' % ('admin' if is_likely_admin_page(content) else 'belirsiz')
        return {'url': url, 'status': status, 'hint': hint}
    return None


def scan_targets(domains, paths, threads=20, timeout=8, user_agent=None, output=None):
    headers = {'User-Agent': user_agent or 'Mozilla/5.0 (AdminFinder/1.0)'}
    results = []
    total = len(domains) * len(paths)
    done = 0
    lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=threads) as exe:
        futures = []
        for d in domains:
            domain = normalize_domain(d)
            if not domain:
                continue
            for p in paths:
                futures.append(exe.submit(worker, domain, p, headers, timeout))

        for fut in as_completed(futures):
            res = fut.result()
            with lock:
                done += 1
                percent = done * 100 // total if total else 100
                print(f"{Fore.YELLOW}[{percent}%] {done}/{total} taranıyor...{Style.RESET_ALL}", end='\r')

            if res:
                results.append(res)
                print('\n' + Fore.GREEN + f"Bulundu: {res['url']} | HTTP: {res['status']} {res['hint']}" + Style.RESET_ALL)
                if output:
                    with open(output, 'a', encoding='utf-8') as f:
                        f.write(f"{res['url']} | {res['status']} | {res['hint']}\n")

    print('\nTarama tamamlandı.')
    return results


def interactive_mode(args):
    print(Fore.CYAN + '\n== Admin Panel Bulucu (Gelişmiş) ==\n' + Style.RESET_ALL)
    domain = input('Hedef domain veya IP (ör: example.com): ').strip()
    if not domain:
        print(Fore.RED + 'Hedef belirtilmedi. Çıkılıyor.' + Style.RESET_ALL)
        return
    domain = normalize_domain(domain)

    wl_path = args.wordlist or DEFAULT_WORDLIST
    paths = load_wordlist(wl_path)
    if not paths:
        print(Fore.YELLOW + f'Wordlist ({wl_path}) bulunamadı veya boş. Varsayılan örnek dorklar kullanılacak.' + Style.RESET_ALL)
        paths = ['admin', 'administrator', 'login', 'admin/login', 'admin.php', 'wp-admin', 'adminpanel']

    threads = args.threads
    timeout = args.timeout
    ua = args.user_agent
    out = args.output

    print(Fore.GREEN + f'Başlatılıyor: {domain} üzerinde {len(paths)} yol test edilecek. İş parçacığı: {threads}' + Style.RESET_ALL)
    scan_targets([domain], paths, threads=threads, timeout=timeout, user_agent=ua, output=out)


def main():
    parser = argparse.ArgumentParser(description='Admin Panel Bulucu - Türkçe')
    parser.add_argument('-d', '--domain', help='Hedef domain (ör: example.com). Eğer verilmezse interactive moda girer.')
    parser.add_argument('-D', '--domains-file', help='Tarama yapılacak domain listesi (her satır bir domain).')
    parser.add_argument('-w', '--wordlist', help='Wordlist (yollar) dosyası', default=DEFAULT_WORDLIST)
    parser.add_argument('-t', '--threads', help='İş parçacığı sayısı', type=int, default=20)
    parser.add_argument('-T', '--timeout', help='HTTP timeout (saniye)', type=int, default=8)
    parser.add_argument('-o', '--output', help='Sonuçların kaydedileceği dosya', default='results.txt')
    parser.add_argument('-u', '--user-agent', help='İsteklerde kullanılacak User-Agent başlığı')
    parser.add_argument('--no-color', help='Renkli çıktı kapat', action='store_true')

    args = parser.parse_args()

    if args.no_color:
        # Basit: disable colorama by setting init to no autoreset? We'll just override names
        global Fore, Style
        class _X:
            def __getattr__(self, name):
                return ''
        Fore = Style = _X()

    # Load wordlist
    paths = load_wordlist(args.wordlist) if args.wordlist else load_wordlist(DEFAULT_WORDLIST)
    if not paths:
        # fallback minimal list
        paths = ['admin', 'administrator', 'login', 'admin/login', 'admin.php', 'wp-admin', 'panel']

    # Build domain list
    domains = []
    if args.domain:
        domains.append(args.domain)
    if args.domains_file:
        if os.path.exists(args.domains_file):
            with open(args.domains_file, 'r', encoding='utf-8', errors='ignore') as f:
                domains += [l.strip() for l in f if l.strip()]
        else:
            print(Fore.RED + f"Domains dosyası bulunamadı: {args.domains_file}")
            sys.exit(1)

    if not domains:
        # interactive
        interactive_mode(args)
        return

    print(Fore.CYAN + f"Hedef domain sayısı: {len(domains)} | Her domain için yol sayısı: {len(paths)}" + Style.RESET_ALL)
    res = scan_targets(domains, paths, threads=args.threads, timeout=args.timeout, user_agent=args.user_agent, output=args.output)

    print(Fore.MAGENTA + f"Toplam bulunan: {len(res)} sonuç. Kaydedilen dosya: {args.output}" + Style.RESET_ALL)


if __name__ == '__main__':
    main()
