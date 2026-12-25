pkill -KILL -u student -x 'alpha|stubborn|gamma|longjob' || true
runuser -u student -- tmux kill-server 2>/dev/null || true
rm -f "${S:?}/longjob.log" "${S:?}/nohup.out"
printf '#!/bin/bash\nwhile :; do sleep 1; done\n' | tee /usr/local/bin/alpha >/usr/local/bin/gamma
printf '#!/bin/bash\ntrap "" TERM HUP INT\nwhile :; do sleep 1; done\n' >/usr/local/bin/stubborn
printf '#!/bin/bash\nwhile :; do date; sleep 1; done\n' >/usr/local/bin/longjob
chmod 755 /usr/local/bin/{alpha,gamma,stubborn,longjob}
for name in alpha alpha alpha stubborn gamma; do
  systemd-run -q --collect --uid=student "/usr/local/bin/$name"
done
sleep 0.5
