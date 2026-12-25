run() { runuser -u nobody -- "$@"; }
cd /tmp
ok 'both begin with a shebang for Bash' 'for f in countdown savedir; do head -n 1 /usr/local/bin/$f | grep -E "^#! ?(/usr)?/bin/(env )?bash" || exit 1; done'
ok 'countdown 3 prints 3, 2, 1, Go!' '[ "$(run countdown 3)" = "$(printf "3\n2\n1\nGo!")" ]'
ok 'countdown 12 works too' '[ "$(run countdown 12 | wc -l)" = 13 ]'
ok 'without an argument the status is 2' 'run countdown; [ $? = 2 ]'
ok 'with a word the status is 2' 'run countdown three; [ $? = 2 ]'
ok 'the message goes to standard error' '[ -n "$(run countdown three 2>&1 >/dev/null)" ] && [ -z "$(run countdown three 2>/dev/null)" ]'
dir=$(mktemp -d)
mkdir "$dir/my files"
echo hello >"$dir/my files/a.txt"
chmod -R a+rwX "$dir"
ok 'savedir packs a directory' 'run savedir "$dir/my files" "$dir/my archive.tgz" && gzip -t "$dir/my archive.tgz" && tar -tzf "$dir/my archive.tgz" | grep "a.txt"'
ok 'savedir ends with 1 if there is no directory' 'run savedir "$dir/nothing" "$dir/x.tgz"; [ $? = 1 ]'
for _ in 1 2 3 4 5 6 7 8 9 10; do grep -qs '^Subject: savedir failed' /var/mail/root && break; sleep 0.5; done
ok 'root got the mail' 'grep "^Subject: savedir failed" /var/mail/root'
finish
