source("methods.R")
x=load_data()$main$excess_ret_net
m=infer(x,seed=20261221)
stopifnot(max(abs(t.test(x)$conf.int-c(m$lo[1],m$hi[1])))<1e-10,
 abs(t.test(x,alternative="greater")$conf.int[1]-m$lower[1])<1e-10,
 max(abs(infer(x+.01,seed=20261221)$lower-m$lower-.01))<1e-10)
for(st in c(TRUE,FALSE))stopifnot(all(bootmeans(rep(1,118),200,6,st)==1))
z=read.csv("results/decisions.csv");d=load_data()$main
stopifnot(all(z$last_input==d$month[60:117]),all(z$month==d$month[61:118]),
 max(abs(as.matrix(z[11:14])-(as.matrix(z[7:10])*x[61:118]+d$bench_ret[61:118])))<1e-10)
p=read.csv("results/power.csv")
stopifnot(nrow(p)==240,all(p$rate>=0 & p$rate<=1),all(sapply(split(p,list(p$model,p$method,p$n)),function(v)all(diff(v$rate)>=0))))
