import requests
import json
import os

# --- Configuration ---
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
ORG_NAME = "chaoss"
API_URL = f"https://api.github.com/orgs/{ORG_NAME}/repos?per_page=100"

headers = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
}

def start_migration():
    # 1. Fetch the repositories
    print(f"Fetching repositories for {ORG_NAME}...")
    response = requests.get(API_URL, headers=headers)
    
    if response.status_code != 200:
        print(f"Failed to fetch repos: {response.status_code} - {response.text}")
        return

    repos_data = response.json()
    
    # 2. Extract full_name (owner/repo)
    repo_names = [repo['full_name'] for repo in repos_data]
    
    if not repo_names:
        print("No repositories found.")
        return

    print(f"Found {len(repo_names)} repositories. Initiating migration...")

    # 3. Prepare the Migration Payload
    migration_url = f"https://api.github.com/orgs/{ORG_NAME}/migrations"
    payload = {
        "lock_repositories": True,
        "repositories": repo_names
    }

    # 4. Make the Authenticated POST call
    migration_response = requests.post(
        migration_url, 
        headers=headers, 
        data=json.dumps(payload)
    )

    if migration_response.status_code == 201:
        print("Migration started successfully!")
        print(json.dumps(migration_response.json(), indent=2))
    else:
        print(f"Migration failed: {migration_response.status_code}")
        print(migration_response.text)

if __name__ == "__main__":
    start_migration()