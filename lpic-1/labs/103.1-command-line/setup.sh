rm -rf "${S:?}/shell" "${S:?}/code.txt"
mkdir -p "$S/shell" /opt/tools/bin
(cd "$S/shell" && touch '*' alpha beta 'two words')
cat >/opt/tools/bin/stage <<'END'
#!/bin/sh
if [ "$STAGE" = exam ]; then echo "code $(echo lpic1 | md5sum | cut -c1-8)"; else echo "STAGE is not exported" >&2; exit 1; fi
END
chmod 755 /opt/tools/bin/stage
chown -R student: "$S/shell"
blank_answers cd_type kernel_release
