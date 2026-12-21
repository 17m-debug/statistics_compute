# Monthly arithmetic spreads in decimals. Percentile intervals, no recentering.
labels4 <- c("t","Newey-West","MBB","Stationary")
bootmeans <- function(x,B,L,stationary=FALSE){
  n <- length(x); stopifnot(L>=1,L<=n)
  cs <- c(0,cumsum(c(x,x)))
  if(!stationary){
    k <- ceiling(n/L); starts <- sample.int(n-L+1,B*k,replace=TRUE)
    len <- rep(L,B*k); len[seq((k-1)*B+1,k*B)] <- n-(k-1)*L
    return(rowSums(matrix(cs[starts+len]-cs[starts],B))/n)
  }
  # Circular runs of geometric length; truncate the last run at n.
  remain <- rep(n,B); total <- numeric(B); id <- seq_len(B)
  while(length(id)){
    start <- sample.int(n,length(id),replace=TRUE)
    len <- pmin(remain[id],1+rgeom(length(id),1/L))
    total[id] <- total[id]+cs[start+len]-cs[start]
    remain[id] <- remain[id]-len
    id <- id[remain[id]>0]
  }
  total/n
}
infer <- function(x,lag=4,L=6,B=9999,seed=NULL){
  if(!is.null(seed)) set.seed(seed)
  n <- length(x); m <- mean(x); y <- x-m
  stopifnot(n>lag,all(is.finite(x)))
  covs <- sapply(1:lag,function(j)sum(y[1:(n-j)]*y[(j+1):n])/n)
  se <- sqrt((mean(y^2)+2*sum(covs*(1-(1:lag)/(lag+1))))/n)
  p <- c(.025,.05,.975)
  q <- rbind(m+qt(p,n-1)*sd(x)/sqrt(n),m+qnorm(p)*se,
    quantile(bootmeans(x,B,L),p,names=FALSE),
    quantile(bootmeans(x,B,L,TRUE),p,names=FALSE))
  data.frame(method=labels4,n=n,estimate=m,lo=q[,1],hi=q[,3],lower=q[,2],
             width=q[,3]-q[,1],mid=(q[,1]+q[,3])/2,reject=q[,2]>0)
}
load_data <- function(){
  read_one <- function(suffix){
    a <- read.csv(paste0("../data/processed/excess_returns",suffix,".csv"))
    stopifnot(identical(a$month,format(seq(as.Date("2017-01-01"),by="month",length.out=118),"%Y-%m")),
      max(abs(a$port_ret_net-a$bench_ret-a$excess_ret_net))<1e-10,
      max(abs(a$port_ret-a$bench_ret-a$excess_ret))<1e-10)
    a
  }
  list(main=read_one(""),same=read_one("_same_close"))
}
save_result <- function(x,name) write.csv(x,paste0("results/",name,".csv"),row.names=FALSE)
