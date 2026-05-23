FROM ubuntu:26.04@sha256:fed6ddb82c61194e1814e93b59cfcb6759e5aa33c4e41bb3782313c2386ed6df

RUN apt-get update
RUN apt-get install -y socat

RUN mkdir -p /srv/app
WORKDIR /srv/app

COPY chall .
COPY run.sh .
COPY flag.txt .
RUN chmod 555 chall
RUN chmod 555 run.sh
RUN chmod 444 flag.txt
RUN mv flag.txt flag-$(md5sum flag.txt | awk '{print $1}').txt

RUN useradd pwn
USER pwn

EXPOSE 6702
CMD ["./run.sh"]

