import pymysql

# Django's MySQL backend imports MySQLdb. PyMySQL provides that interface
# without a C compiler, which matters on Windows with current Python versions.
pymysql.install_as_MySQLdb()
