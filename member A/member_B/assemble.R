source("extended.R")
a <- read.csv("A_rolling.csv",fileEncoding="UTF-8-BOM")
cdata <- read.csv("C_power.csv")
actual <- 100*(comp(pair[,1])-comp(pair[,2]))
stopifnot(identical(a[[1]],dat$month),all(is.na(a[[2]][1:11])),
          max(abs(100*a[[2]][12:118]-actual))<1e-7,
          max(abs(dat$excess_ret_net-(pair[,1]-pair[,2])))<1e-9)
z <- read.csv("results/extension.csv")
base <- read.csv("results/summary.csv")
stopifnot(nrow(z)==24,all(table(z$id,z$method)==1),all(z$M==2000),all(z$B==999),
          all(z$width>0),all(z$cover>=0 & z$cover<=1),all(z$reject>=0 & z$reject<=1))
for(nm in names(plan)) stopifnot(all(z[[nm]]==rep(plan[[nm]],each=4)))
keys <- c("id","model","n","k","L","M","B","seed","method","cover","cover_mcse","width","width_mcse","reject","reject_mcse","cp_minus_t","diff_mcse")
full <- rbind(base[keys],z[keys])
full$ace <- abs(full$cover-.95)
full$target <- ifelse(full$id==26,"annual_compound_gap","monthly_mean")
stopifnot(nrow(full)==104,all(full$seed==20261221+full$id),
          max(abs(full$cover_mcse-sqrt(full$cover*(1-full$cover)/1999)))<1e-10)
write.csv(full,"results/all_scenarios.csv",row.names=FALSE)
b <- subset(z,id==21)
check <- do.call(rbind,lapply(c(0,.0025),function(effect){
 u <- subset(cdata,model=="AR3" & n==118 & mu==effect)
 u <- u[match(c("t","Newey-West","MBB","Stationary"),u$method),]
 stopifnot(nrow(u)==4,all(u$M==1000),all(u$B==499))
 rate <- if(effect==0)b$reject else b$power025
 se <- if(effect==0)b$reject_mcse else b$power025_mcse
 data.frame(mu_pp=100*effect,method=b$method,rate_B=rate,rate_C=u$rate,
            difference=rate-u$rate,se_independent=sqrt(se^2+u$mcse^2))
}))
stopifnot(all(is.finite(check$rate_C)))
write.csv(check,"results/crosscheck.csv",row.names=FALSE)
print(check)
