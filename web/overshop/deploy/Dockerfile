FROM golang:1.24-alpine AS build

WORKDIR /src
COPY src/main.go ./main.go
RUN go build -o /out/overshop ./main.go

FROM alpine:3.22

WORKDIR /app
COPY --from=build /out/overshop /app/overshop
COPY src/static /app/static

RUN echo "goctf{flag_placeholder}" > /flag.txt

EXPOSE 8080
ENTRYPOINT ["/app/overshop"]
