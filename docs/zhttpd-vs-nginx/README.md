# zhttpd vs nginx on infra-test (2026-12-03)

HTTP/1.1 static files over loopback, 64 connections, one worker per server pinned to CPU 0, `oha` 1.16.0 on
CPUs 1-7, 15 s per run after a 3 s warm-up, 3 repetitions in ABBA order (medians). Run with
`bench/zhttpd_vs_nginx.py run` of [pyrlyn/zhttpd](https://github.com/pyrlyn/zhttpd) at `82d0f31`
(zhttpd 0.1.0, nginx 1.30.8, both linked with OpenSSL 3.5.9) on the Lima VM `infra-test`
(8 vCPU aarch64, Ubuntu 24.04, 14 other containers idle).

![keep-alive](zhttpd-vs-nginx-ka.svg)
![new connection per request](zhttpd-vs-nginx-new-conn.svg)

The reports are [zbmk](https://github.com/pyrlyn/zbmk) `format_version` 5 `http_load` documents,
converted from the oha results by `scripts/zhttpd_results_to_zbmk.py`; they were not written by `zbmk run`.

```sh
python3 scripts/zhttpd_results_to_zbmk.py RESULTS_DIR zhttpd-vs-nginx-ka.json ka
python3 scripts/zhttpd_results_to_zbmk.py RESULTS_DIR zhttpd-vs-nginx-new-conn.json new-conn
pyrlyn-charts zbmk zhttpd-vs-nginx-ka.json docs/zhttpd-vs-nginx --ours zhttpd
```

`RESULTS_DIR` is the `docs/benchmarks/` directory that `bench/zhttpd_vs_nginx.py` writes.
The library thins the category labels on the ordered axis, so only the 1 KiB and 1 MiB labels are
drawn; the bars are 1 KiB, 100 KiB, 1 MiB and 10 MiB from left to right.
