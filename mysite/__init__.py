"""Configuración inicial del paquete mysite."""
import pymysql

# PyMySQL es 100% Python puro, así que funciona en Vercel sin compilar mysqlclient (C).
# Django 6.1 exige mysqlclient >= 2.2.1; ajustamos version_info para compatibilidad.
pymysql.version_info = (2, 2, 1, 'final', 0)
pymysql.install_as_MySQLdb()
