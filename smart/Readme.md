pip install -r requirements.txt
python setup_mysql.py


Option B: Manual setup

Login to MySQL as root:

mysql -u
Create database:
CREATE DATABASE smartclean CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;


Update your .env file with your MySQL credentials:

DB_NAME=smartclean
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306


python manage.py makemigrations
python manage.py migrate


python manage.py runserver



Demo Accounts:
Admin: admin/admin123
Customer: customer/demo123
Worker: worker/demo123

---

### **How to Run the Script**

1. **Make sure your virtual environment is activated**  
   (if you use one for your Django project).

2. **Ensure your database is migrated**  
   (run `python manage.py migrate` if you haven’t already).

3. **Run the script from your project root:**

   ```bash
   python setup_demo_data.py
   ```

---

### **What Happens When You Run It?**

- It will create demo roles, users, services, additional services, and pricing rules.
- You’ll see output in the terminal confirming what was created.
- At the end, it will show you the demo account credentials for admin, customer, and worker.

---

**Note:**  
If you see errors like “Import could not be resolved,” make sure:
- You are running the script from the project root (where `manage.py` is).
- Your virtual environment is activated.
- Django and your app dependencies are installed.

---

Would you like me to run this script for you now? If yes, please confirm!