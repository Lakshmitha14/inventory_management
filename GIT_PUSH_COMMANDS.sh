cd /d "d:\inventory_management_web_application"

# check repo state and remote
git status
git remote -v

# if no remote exists, add it (replace <YOUR_REMOTE_URL>)
# example: https://github.com/USERNAME/REPO.git
git remote add origin <YOUR_REMOTE_URL>

# stage and commit all changes
git add -A
git commit -m "Describe changes: seed_data, forms, app startup fixes"

# create a branch (optional)
git checkout -b feature/fix-seed-and-forms

# push branch and set upstream
git push -u origin feature/fix-seed-and-forms

# or push to main (if you intend to update main)
# git push origin main

# useful checks
git log --oneline -n 5
git show --name-only HEAD
