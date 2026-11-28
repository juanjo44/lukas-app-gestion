-- Se ejecuta solo la primera vez que se crea el volumen de PostgreSQL.
-- La base "lukas" la crea la imagen (POSTGRES_DB); aquí se agrega la de MLflow.
CREATE DATABASE mlflow;
