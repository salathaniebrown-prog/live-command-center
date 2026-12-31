#!/usr/bin/env bash
exec java -XX:+UseZGC -XX:+ZGenerational -Xms512m -Xmx2g -XX:+HeapDumpOnOutOfMemoryError -jar app.jar
