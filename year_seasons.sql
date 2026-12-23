SELECT district, season, count(*) AS samples,
       round(avg(pm25),2) AS pm, round(avg(noise),2) AS db_avg,
       round(avg(traffic),1) AS vehicles,
       round(corr(traffic,pm25),3) AS air_r, round(corr(traffic,noise),3) AS noise_r
FROM year_raw
GROUP BY district, season
