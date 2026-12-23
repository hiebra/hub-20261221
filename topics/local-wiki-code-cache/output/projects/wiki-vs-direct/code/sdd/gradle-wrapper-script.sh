#!/bin/sh
v=9.9.1; grep -q 'JavaLanguageVersion.of(21)' build.gradle && v=8.10.2
exec /tmp/claude-0/s/358038966993/scratchpad/tools/gradle-$v/bin/gradle ${GRADLE_NET---offline} --console=plain --max-workers=2 "$@"
