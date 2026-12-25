pkill -u student -x ssh || true
runuser -u student -- gpgconf --kill all 2>/dev/null || true
rm -rf "${S:?}/.ssh" "${S:?}/.gnupg"
rm -f "${S:?}"/{student.asc,secret.txt.gpg,secret.txt.sig}
echo 'The answer is 42.' >"$S/secret.txt"
chown student: "$S/secret.txt"
