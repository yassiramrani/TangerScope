WITH weighted AS (
  SELECT district, substr(period,1,7) AS year_month,
         count(*) AS hours_seen, sum(samples) AS readings, sum(alerts) AS alerts,
         sum(pm25_avg*samples)/sum(samples) AS pm,
         sum(noise_avg*samples)/sum(samples) AS db_avg,
         sum(ph_avg*samples)/sum(samples) AS ph
  FROM tangerscope.hourly
  GROUP BY district, substr(period,1,7)
)
SELECT district, year_month, hours_seen, readings, alerts,
       round(pm,3) AS pm25_avg, round(db_avg,3) AS noise_avg, round(ph,3) AS ph_avg,
       round(100*(1-(least(1.0,pm/75.0)
           + least(1.0,greatest(0.0,(db_avg-40.0)/40.0))
           + least(1.0,abs(ph-7.0)/2.0))/3.0),1) AS score
FROM weighted
