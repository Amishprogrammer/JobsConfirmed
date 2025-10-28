## Deployment for On-premise

- Redis : v8.2 image is fetched and container is spawned

- Mongo : Custom image is built with Dockerfile.mongo in which 
          v8.0 image is fetched and basic utilities are installed
        : Mongo dump is copied into the container
        : Basic dump is restored onto container

- Minio : Latest minio is fetched and ran up with the MINIO_ACCESS_KEY and MINIO_SECRET_KEY in the env
        : Bucket needs to be created in case of minio
        : Move inside the container
        : mc alias set jc_minio http://localhost:9000 MINIO_ACCESS_KEY MINIO_SECRET_KEY
        : mc mb jc_minio/jobsconfirmed
        : mc anonymous set none jc_minio/jobsconfirmed

- Web Backend : Custom image is built with Dockerfile.jc-web-backend
              : Command to build image to be ran from top level dir as code is in sibling directory
                - docker build -t jc-web-backend:latest -f jc_deployment/Dockerfile.jc-web-backend .
                - Add --no-cache to build from scratch
              : environment varibles to be passed at runtime from docker compose file

- Web App : Custom image is built with Dockerfile.jc-web-app
          : Command to build image to be ran from top level dir as code is in sibling directory
            - docker build -t jc-web-app:latest -f jc_deployment/Dockerfile.jc-web-app .
            - Add --no-cache to build from scratch
          : environment varibles are copied as part of the .env file
            as variables are injected during the build