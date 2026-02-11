"""
GitHub PR Data Collector

This script demonstrates how to collect PR data from GitHub API
and construct training data for code generation models.

Usage:
    python github_pr_collector.py --owner <owner> --repo <repo> --token <token>
"""

import argparse
import json
import os
import time
from typing import List, Dict, Optional
import requests
from pr_data_builder import PRDataBuilder


class GitHubPRCollector:
    """Collect PR data from GitHub API"""
    
    def __init__(self, github_token: str):
        """
        Initialize GitHub PR Collector
        
        Args:
            github_token: GitHub personal access token
        """
        self.token = github_token
        self.headers = {
            'Authorization': f'token {github_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        self.base_url = 'https://api.github.com'
    
    def get_merged_prs(
        self,
        owner: str,
        repo: str,
        state: str = 'closed',
        per_page: int = 30,
        max_pages: int = 10
    ) -> List[Dict]:
        """
        Get merged pull requests from a repository
        
        Args:
            owner: Repository owner
            repo: Repository name
            state: PR state ('open', 'closed', 'all')
            per_page: Number of PRs per page
            max_pages: Maximum number of pages to fetch
        
        Returns:
            List of PR data dictionaries
        """
        prs = []
        
        for page in range(1, max_pages + 1):
            url = f'{self.base_url}/repos/{owner}/{repo}/pulls'
            params = {
                'state': state,
                'per_page': per_page,
                'page': page,
                'sort': 'updated',
                'direction': 'desc'
            }
            
            print(f"Fetching page {page}...")
            response = requests.get(url, headers=self.headers, params=params)
            
            if response.status_code != 200:
                print(f"Error: {response.status_code} - {response.text}")
                break
            
            page_prs = response.json()
            if not page_prs:
                break
            
            # Filter only merged PRs
            merged_prs = [pr for pr in page_prs if pr.get('merged_at')]
            prs.extend(merged_prs)
            
            print(f"Found {len(merged_prs)} merged PRs on page {page}")
            
            # Rate limiting
            time.sleep(1)
        
        return prs
    
    def get_pr_details(self, owner: str, repo: str, pr_number: int) -> Dict:
        """
        Get detailed information about a specific PR
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number
        
        Returns:
            PR details dictionary
        """
        url = f'{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}'
        response = requests.get(url, headers=self.headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch PR {pr_number}: {response.text}")
        
        return response.json()
    
    def get_pr_diff(self, owner: str, repo: str, pr_number: int) -> str:
        """
        Get the diff for a PR
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number
        
        Returns:
            Diff text
        """
        url = f'{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}'
        headers = self.headers.copy()
        headers['Accept'] = 'application/vnd.github.v3.diff'
        
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch diff for PR {pr_number}: {response.text}")
        
        return response.text
    
    def get_linked_issue(self, owner: str, repo: str, pr_body: str) -> Optional[str]:
        """
        Extract and fetch linked issue content from PR body
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_body: PR description body
        
        Returns:
            Issue content if found, None otherwise
        """
        if not pr_body:
            return None
        
        # Common patterns for issue references
        import re
        patterns = [
            r'#(\d+)',  # #123
            r'fixes #(\d+)',  # fixes #123
            r'closes #(\d+)',  # closes #123
            r'resolves #(\d+)',  # resolves #123
        ]
        
        for pattern in patterns:
            match = re.search(pattern, pr_body, re.IGNORECASE)
            if match:
                issue_number = match.group(1)
                try:
                    issue = self.get_issue(owner, repo, int(issue_number))
                    return issue.get('body', '')
                except:
                    pass
        
        return None
    
    def get_issue(self, owner: str, repo: str, issue_number: int) -> Dict:
        """
        Get issue details
        
        Args:
            owner: Repository owner
            repo: Repository name
            issue_number: Issue number
        
        Returns:
            Issue data dictionary
        """
        url = f'{self.base_url}/repos/{owner}/{repo}/issues/{issue_number}'
        response = requests.get(url, headers=self.headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch issue {issue_number}: {response.text}")
        
        return response.json()
    
    def get_pr_files(self, owner: str, repo: str, pr_number: int) -> List[str]:
        """
        Get list of files changed in a PR
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number
        
        Returns:
            List of file paths
        """
        url = f'{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/files'
        response = requests.get(url, headers=self.headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch files for PR {pr_number}: {response.text}")
        
        files = response.json()
        return [f['filename'] for f in files]
    
    def collect_pr_data(self, owner: str, repo: str, pr_number: int) -> Dict:
        """
        Collect all data for a single PR
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number
        
        Returns:
            Complete PR data dictionary
        """
        print(f"Collecting data for PR #{pr_number}...")
        
        # Get PR details
        pr_details = self.get_pr_details(owner, repo, pr_number)
        
        # Get diff
        diff_text = self.get_pr_diff(owner, repo, pr_number)
        
        # Get linked issue
        issue_content = self.get_linked_issue(owner, repo, pr_details.get('body', ''))
        
        # Get changed files
        changed_files = self.get_pr_files(owner, repo, pr_number)
        
        return {
            'id': f"{owner}-{repo}-PR-{pr_number}",
            'title': pr_details['title'],
            'description': pr_details.get('body', ''),
            'diff': diff_text,
            'issue_content': issue_content,
            'labels': [label['name'] for label in pr_details.get('labels', [])],
            'changed_files': changed_files,
            'metadata': {
                'owner': owner,
                'repo': repo,
                'pr_number': pr_number,
                'author': pr_details['user']['login'],
                'created_at': pr_details['created_at'],
                'merged_at': pr_details.get('merged_at'),
                'additions': pr_details.get('additions', 0),
                'deletions': pr_details.get('deletions', 0),
                'changed_files_count': len(changed_files),
            }
        }


def filter_valid_prs(pr_list: List[Dict], max_changes: int = 500) -> List[Dict]:
    """
    Filter PRs based on quality criteria
    
    Criteria:
    1. Must be merged
    2. Not too large (< max_changes lines)
    3. Has meaningful description
    4. Changes source code files (not just docs/configs)
    
    Args:
        pr_list: List of PR data
        max_changes: Maximum number of line changes
    
    Returns:
        Filtered PR list
    """
    filtered = []
    
    for pr in pr_list:
        metadata = pr.get('metadata', {})
        
        # Check if merged
        if not metadata.get('merged_at'):
            continue
        
        # Check size
        total_changes = metadata.get('additions', 0) + metadata.get('deletions', 0)
        if total_changes > max_changes:
            print(f"Skipping PR {pr['id']}: too large ({total_changes} lines)")
            continue
        
        # Check description
        if not pr.get('title') or len(pr.get('title', '')) < 10:
            print(f"Skipping PR {pr['id']}: no meaningful title")
            continue
        
        # Check if changes source code
        changed_files = pr.get('changed_files', [])
        source_files = [f for f in changed_files if f.endswith(('.py', '.js', '.java', '.go', '.rs', '.cpp', '.c'))]
        if not source_files:
            print(f"Skipping PR {pr['id']}: no source code changes")
            continue
        
        filtered.append(pr)
    
    return filtered


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Collect PR data from GitHub')
    # parser.add_argument('--owner', required=True, help='Repository owner')
    # parser.add_argument('--repo', required=True, help='Repository name')
    # parser.add_argument('--token', required=True, help='GitHub personal access token')
    parser.add_argument('--output-dir', default='./training_data', help='Output directory')
    parser.add_argument('--max-prs', type=int, default=2, help='Maximum number of PRs to process')
    parser.add_argument('--max-changes', type=int, default=200, help='Maximum line changes per PR')
    #parser.add_argument('--repo-path', required=True, help='Local path to cloned repository')
    
    args = parser.parse_args()
    args.token = ''
    args.owner = "huggingface"
    args.repo = "diffusers"
    args.repo_path = r"D:\job_code\repos"
    args.output_dir = r"D:\job_code\repos"

    # Initialize collector and builder
    collector = GitHubPRCollector(args.token)
    builder = PRDataBuilder(output_dir=args.output_dir)
    
    print(f"Collecting PRs from {args.owner}/{args.repo}...")
    
    # Get merged PRs
    prs = collector.get_merged_prs(args.owner, args.repo, max_pages=2)
    print(f"Found {len(prs)} merged PRs")
    
    # Collect detailed data for each PR
    pr_data_list = []
    for i, pr in enumerate(prs[:args.max_prs]):
        try:
            pr_data = collector.collect_pr_data(args.owner, args.repo, pr['number'])
            pr_data_list.append(pr_data)
            print(f"Collected {i+1}/{min(len(prs), args.max_prs)}")
            time.sleep(1)  # Rate limiting
        except Exception as e:
            print(f"Error collecting PR {pr['number']}: {e}")
    
    # Filter valid PRs
    print(f"\nFiltering PRs...")
    valid_prs = filter_valid_prs(pr_data_list, max_changes=args.max_changes)
    print(f"Valid PRs: {len(valid_prs)}/{len(pr_data_list)}")
    
    # Build training instances
    print(f"\nBuilding training instances...")
    for i, pr_data in enumerate(valid_prs):
        try:
            instance = builder.build_training_instance(
                pr_id=pr_data['id'],
                pr_title=pr_data['title'],
                pr_description=pr_data['description'],
                diff_text=pr_data['diff'],
                repo_path=args.repo_path,
                issue_content=pr_data.get('issue_content'),
                labels=pr_data.get('labels'),
                metadata=pr_data.get('metadata')
            )
            
            # Save in both formats
            builder.save_instance(instance, format='standard')
            builder.save_instance(instance, format='training')
            
            print(f"Processed {i+1}/{len(valid_prs)}: {pr_data['id']}")
            
        except Exception as e:
            print(f"Error building instance for {pr_data['id']}: {e}")
    
    print(f"\nDone! Training data saved to {args.output_dir}")
    print(f"Total instances created: {len(valid_prs)}")


if __name__ == '__main__':
    main()
