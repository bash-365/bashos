ok 'the queue office has the right address' 'lpstat -v office | grep "socket://printer.lpic1.test:9100"'
ok 'office is enabled and accepts jobs' 'lpstat -p office | grep -w enabled && lpstat -a office | grep "accepting requests" && ! lpstat -a office | grep "not accepting"'
ok 'office is the default printer' 'lpstat -d | grep "destination: office"'
ok 'the job draft.txt is gone' 'lpq -P reception | grep invoice.txt && ! lpq -P reception | grep draft.txt'
ok 'the other two jobs are still there' 'lpq -P reception | grep invoice.txt && lpq -P reception | grep letter.txt'
ok 'reception is enabled' 'lpstat -p reception | grep -w enabled || lpstat -p reception | grep "now printing"'
ok 'reception accepts jobs' 'lpstat -a reception | grep "reception accepting"'
ok 'cups_port is right' '[ "$(answer cups_port)" = 631 ]'
finish
