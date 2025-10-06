cd /d "d:\inventory_management_web_application"

# ensure repo initialized
git init

# stage and commit all changes
git add -A
git commit -m "Prepare project for GitHub: apply fixes and seed data"

# set main branch and add remote (replace if you prefer a different branch)
git branch -M main
git remote remove origin 2>nul || true
git remote add origin https://github.com/Lakshmitha14/inventory_management.git

# push and set upstream
git push -u origin main

# optional: push a feature branch instead
# git checkout -b feature/fix-forms
# git push -u origin feature/fix-forms
# or push to main (if you intend to update main)
# git push origin main

# useful checks
git log --oneline -n 5
git show --name-only HEAD
