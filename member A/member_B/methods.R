# All returns in percentage points. Base R only.
generate <- function(n=118, mu=0, sigma=4.2045, rho=0, arch=0, beta=0, df=Inf) {
  stopifnot(abs(rho)<1, arch>=0, beta>=0, arch+beta<1, df>2)
  v <- sigma^2*(1-rho^2)
  N <- n+500L
  z <- if(is.infinite(df)) rnorm(N) else rt(N,df)*sqrt((df-2)/df)
  h <- v
  e <- sqrt(v)*z
  if(arch>0) for(i in 2:N) {
    h <- v*(1-arch-beta)+arch*e[i-1]^2+beta*h
    e[i] <- sqrt(h)*z[i]
  }
  mu+as.numeric(tail(stats::filter(e,rho,method="recursive"),n))
}

intervals <- function(x,B=999L,k=6L,L=4L) {
  n <- length(x)
  stopifnot(k>=1,k<n,L>=0,L<n,all(is.finite(x)))
  m <- mean(x)
  probs <- c(.025,.975,.05)
  g <- as.numeric(acf(x,type="covariance",lag.max=L,plot=FALSE)$acf)
  lr <- g[1]+2*sum(g[-1]*(1-seq_len(L)/(L+1)))
  # Each column is a separate bootstrap sample.
  pct <- function(idx) quantile(colMeans(matrix(x[idx],n)),probs,names=FALSE)
  s <- sample.int(n-k+1,ceiling(n/k)*B,replace=TRUE)
  idx <- matrix(outer(0:(k-1),s,"+"),ncol=B)[seq_len(n),,drop=FALSE]
  mb <- pct(idx)
  # For each position, find the most recent random restart.
  pos <- seq_len(n*B)
  reset <- runif(n*B)<1/k
  reset[seq.int(1,n*B,by=n)] <- TRUE
  last <- cummax(pos*reset)
  start <- sample.int(n,n*B,replace=TRUE)
  sb <- pct((start[last]-1+pos-last)%%n+1)
  ans <- rbind(t=m+qt(probs,n-1)*sd(x)/sqrt(n),
               NW=m+qnorm(probs)*sqrt(lr/n),MBB=mb,SB=sb)
  colnames(ans) <- c("lower","upper","lower_one")
  ans
}

scenarios <- data.frame(model=c("IID","AR_real","AR_neg","AR_pos","AR_strong",
                                 "GARCH","AR_GARCH","AR_GARCH_t5"),
                        rho=c(0,-.12,-.4,.2,.6,0,.2,.2),
                        arch=c(rep(0,5),rep(.1,3)),
                        beta=c(rep(0,5),rep(.85,3)),df=c(rep(Inf,7),5))
experiment <- function(row,M,B,n=118L,k=6L,L=4L,seed=20261221) {
  set.seed(seed)
  raw <- replicate(M,{
    x <- generate(n=n,rho=row$rho,arch=row$arch,beta=row$beta,df=row$df)
    a <- intervals(x,B,k,L)
    cbind(cover=a[,1]<=0 & a[,2]>=0,width=a[,2]-a[,1],
          reject=a[,3]>0, power025=a[,3]+.25>0,power050=a[,3]+.50>0)
  })
  avg <- apply(raw,1:2,mean)
  se <- apply(raw,1:2,sd)/sqrt(M)
  colnames(se) <- paste0(colnames(se),"_mcse")
  delta <- sweep(raw[,"cover",],2,raw["t","cover",],"-")
  data.frame(row,n=n,k=k,L=L,M=M,B=B,seed=seed,method=rownames(avg),avg,se,
             cp_minus_t=rowMeans(delta),diff_mcse=apply(delta,1,sd)/sqrt(M),
             row.names=NULL)
}
