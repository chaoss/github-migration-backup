import os
import sys
import json
import requests
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
TOKEN = os.getenv("GITHUB_TOKEN")
ORG = os.getenv("GITHUB_ORG")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
}

def start_migration():
    """Fetches all repos and starts a migration."""
    print(f"🚀 Fetching repositories for {ORG}...")
    repo_url = f"https://api.github.com/orgs/{ORG}/repos?per_page=100"
    res = requests.get(repo_url, headers=HEADERS)
    
    if res.status_code != 200:
        print(f"❌ Error fetching repos: {res.text}")
        return

    repo_names = [r['full_name'] for r in res.json()]
    print(f"📦 Found {len(repo_names)} repos. Starting migration...")

    payload = {"lock_repositories": True, "repositories": repo_names}
    migrate_url = f"https://api.github.com/orgs/{ORG}/migrations"
    
    res = requests.post(migrate_url, headers=HEADERS, json=payload)
    if res.status_code == 201:
        data = res.json()
        print(f"✅ Migration Started! ID: {data['id']}")
        print(f"Status: {data['state']}")
    else:
        print(f"❌ Failed to start: {res.text}")

def check_status(migration_id):
    """Checks the status of a specific migration."""
    url = f"https://api.github.com/orgs/{ORG}/migrations/{migration_id}"
    res = requests.get(url, headers=HEADERS)
    
    if res.status_code == 200:
        data = res.json()
        print(f"📊 Migration {migration_id} Status: {data['state']}")
        print(f"Repositories: {len(data['repositories'])}")
        if data['state'] == 'exported':
            print("💾 Archive is ready for download.")
    else:
        print(f"❌ Error: {res.text}")

def download_archive(migration_id):
    """Downloads the migration archive (tar.gz)."""
    url = f"https://api.github.com/orgs/{ORG}/migrations/{migration_id}/archive"
    print(f"📥 Requesting archive for migration {migration_id}...")
    
    # stream=True is important for potentially large files
    with requests.get(url, headers=HEADERS, stream=True) as r:
        if r.status_code == 200:
            filename = f"migration_{ORG}_{migration_id}.tar.gz"
            with open(filename, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"✅ Archive saved to: {filename}")
        elif r.status_code == 404:
            print("❌ Archive not ready yet or already expired (GitHub keeps them for 7 days).")
        else:
            print(f"❌ Failed to download: {r.status_code}")

def unlock_repositories(migration_id):
    """Unlocks all repositories associated with a specific migration."""
    # 1. Get the list of repositories from the migration status
    url = f"https://api.github.com/orgs/{ORG}/migrations/{migration_id}"
    res = requests.get(url, headers=HEADERS)
    
    if res.status_code != 200:
        print(f"❌ Could not find migration {migration_id}: {res.text}")
        return

    repos = res.json().get("repositories", [])
    if not repos:
        print(f"❓ No repositories found for migration {migration_id}.")
        return

    print(f"🔓 Attempting to unlock {len(repos)} repositories...")

    # 2. Iterate and DELETE the lock for each repo
    for repo in repos:
        repo_name = repo['name'] # The API returns full objects in the repo list
        unlock_url = f"https://api.github.com/orgs/{ORG}/migrations/{migration_id}/repos/{repo_name}/lock"
        
        unlock_res = requests.delete(unlock_url, headers=HEADERS)
        
        if unlock_res.status_code == 204:
            print(f"✅ Unlocked: {repo_name}")
        else:
            print(f"❌ Failed to unlock {repo_name}: {unlock_res.status_code}")

def main():
    parser = argparse.ArgumentParser(description="GitHub Organization Migration Tool")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Start Command
    subparsers.add_parser("start", help="Start a new migration for the org")

    # Status Command
    status_parser = subparsers.add_parser("status", help="Check status of a migration")
    status_parser.add_argument("id", type=int, help="The Migration ID")

    # Download Command
    download_parser = subparsers.add_parser("download", help="Download a migration archive")
    download_parser.add_argument("id", type=int, help="The Migration ID")
   
    unlock_parser = subparsers.add_parser("unlock", help="Unlock all repos in a migration")
    unlock_parser.add_argument("id", type=int, help="The Migration ID")


    args = parser.parse_args()

    if not TOKEN or not ORG:
        print("❌ Error: GITHUB_TOKEN and GITHUB_ORG must be set in .env")
        sys.exit(1)

    if args.command == "start":
        start_migration()
    elif args.command == "status":
        check_status(args.id)
    elif args.command == "download":
        download_archive(args.id)
    elif args.command == "unlock":
        unlock_repositories(args.id)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()