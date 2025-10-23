## Deployment for On-premise

- Redis : v8.2 image is fetched and container is spawned

- Mongo : v8.0 image is fetched and basic utilities are installed
        : Mongo dump is copied into the container
        : Basic dump is restored onto container

- Minio : Latest minio is fetched and ran up with the MINIO_ACCESS_KEY and MINIO_SECRET_KEY in the env
        : Bucket needs to be created in case of minio
        : Move inside the container
        : mc alias set jc_minio http://localhost:9000 MINIO_ACCESS_KEY MINIO_SECRET_KEY
        : mc mb jc_minio/jobsconfirmed
        : mc anonymous set none jc_minio/jobsconfirmed