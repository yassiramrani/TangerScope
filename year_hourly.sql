SELECT district, substr(ts,1,13) AS period, count(*) AS samples, sum(alarm) AS alerts,
       avg(pm25) AS pm25_avg, avg(noise) AS noise_avg, avg(ph) AS ph_avg
FROM year_raw
GROUP BY district, substr(ts,1,13)
