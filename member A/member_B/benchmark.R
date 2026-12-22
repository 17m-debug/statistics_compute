source("methods.R")
# Separate, equivalent implementations, validated against intervals() below.
bench_ci <- function(x,method,B=999L,k=6L,L=4L){
 n <- length(x)
 probs <- c(.025,.975,.05)
 if(method=="t") return(mean(x)+qt(probs,n-1)*sd(x)/sqrt(n))
 if(method=="NW"){
   g <- as.numeric(acf(x,type="covariance",lag.max=L,plot=FALSE)$acf)
   lr <- g[1]+2*sum(g[-1]*(1-seq_len(L)/(L+1)))
   return(mean(x)+qnorm(probs)*sqrt(lr/n))
 }
 if(method=="MBB"){
   s <- sample.int(n-k+1,ceiling(n/k)*B,replace=TRUE)
   idx <- matrix(outer(0:(k-1),s,"+"),ncol=B)[seq_len(n),,drop=FALSE]
 } else {
   pos <- seq_len(n*B)
   reset <- runif(n*B)<1/k
   reset[seq.int(1,n*B,by=n)] <- TRUE
   last <- cummax(pos*reset)
   start <- sample.int(n,n*B,replace=TRUE)
   idx <- (start[last]-1+pos-last)%%n+1
 }
 quantile(colMeans(matrix(x[idx],n)),probs,names=FALSE)
}
benchmark <- function(){
 set.seed(427)
 paths <- replicate(100,generate(rho=-.12),simplify=FALSE)
 keys <- c("t","NW","MBB","SB")
 set.seed(211)
 target <- intervals(paths[[1]])
 set.seed(211)
 test <- t(sapply(keys,function(m) bench_ci(paths[[1]],m)))
 stopifnot(max(abs(test-target))<1e-10)
 elapsed <- matrix(0,7,4,dimnames=list(NULL,keys))
 for(i in 1:7) for(m in sample(keys)){
   reps <- if(m=="t") 40 else if(m=="NW") 10 else 1
   gc()
   elapsed[i,m] <- system.time(for(j in seq_len(reps)) for(x in paths) bench_ci(x,m),gcFirst=FALSE)[["elapsed"]]*10/reps
 }
 write.csv(elapsed,"results/time_ms.csv",row.names=FALSE)
 print(apply(elapsed,2,median))
}
if(sys.nframe()==0L) benchmark()
