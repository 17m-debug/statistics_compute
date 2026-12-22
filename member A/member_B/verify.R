source("methods.R")
d <- read.csv("results/summary.csv")
stopifnot(nrow(d)==80, all(table(d$id,d$method)==1),all(d$M==2000),all(d$B==999),
          all(d$reject<=d$power025),all(d$power025<=d$power050),
          all(d$n==rep(c(rep(118,12),60,60,240,240,rep(118,4)),each=4)),
          all(d$k==rep(c(rep(6,16),3,3,12,12),each=4)),
          all(d$L==rep(c(rep(4,16),3,3,12,12),each=4)))
x <- read.csv("monthly.csv")$excess_ret_net*100
n <- length(x)
for (k in c(3,6,12)){
  B <- 999
  set.seed(93)
  a <- intervals(x,B,k,4)
  stopifnot(max(abs(a[1,1:2]-t.test(x)$conf.int))<1e-10)
  u <- x-mean(x)
  w <- pmax(1-abs(outer(seq_len(n),seq_len(n),"-"))/5,0)
  se <- sqrt(sum(w*outer(u,u)))/n
  stopifnot(max(abs(a[2,]-mean(x)-se*qnorm(c(.025,.975,.05))))<1e-10)
  set.seed(93)
  mb <- replicate(B,{
    starts <- sample.int(n-k+1,ceiling(n/k),TRUE)
    ix <- unlist(lapply(starts,function(i) i:(i+k-1)))
    mean(x[ix[1:n]])
  })
  restart <- matrix(runif(n*B)<1/k,n)
  start <- matrix(sample.int(n,n*B,TRUE),n)
  sb <- sapply(1:B,function(j){
    ix <- start[,j]
    for(i in 2:n) if(!restart[i,j]) ix[i] <- ix[i-1]%%n+1
    mean(x[ix])
  })
  for(j in 3:4) stopifnot(max(abs(a[j,]-quantile(if(j==3) mb else sb,c(.025,.975,.05))))<1e-10)
  set.seed(93)
  stopifnot(max(abs(intervals(x+.5,B,k,4)-a-.5))<1e-10)
}
cat("PASS: grid, monotonicity, t, NW, MBB, SB, location shift\n")
