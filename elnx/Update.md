```bash
workon elnx
git pull origin master
cd elnx
git pull origin master
cd ..
python manage.py migrate
python manage.py link_frontend -d elnx/frontend
cd elnx/frontend
npm i
deploy
```