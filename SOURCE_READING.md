# Source reading and boundaries

Paper: Holtzman, West, Shwartz, Choi and Zettlemoyer, EMNLP2021, ACL2021.emnlp-main.564,14pages; SHA256c32c3b626219a8d579fc06d380c78fc6b50a260cb68f358a9b8e0300bb960e50. All779layoutlines read in contiguous1–250,251–520,521–779. All3figures and7tables visually inspected physical1,4,6,7,8,13,14; offline page renders privateqa. No missing paper pages.

Pinned source ffc22c6352f41ae1519c370564c9f4cb993fed75: score.py164lines andutils.py529lines readEOF; data_loaders.py1–116readforCOPAonly; README+DATA_README198linesreadEOF; requirementsread. Otherdatasetloaders117–752notfullyread/notreproduced. Full14pagepaper remains thoroughly read. No LICENSE in pinnedtree, upstream private.

Equations1/2 and3.2: plainlogprob, per-tokenmean, relation-domain subtraction; colonunconditional control follows source. Reverse COPA changes because↔so, identicaltargets produce fourequivalentpredictors. Paper already explains imperfectlinguisticinverses; consistency doesnotprove correctness. Table6GPT2smalldevreference LM.610/AVG.632/DCPMI.628/UNC.564. NewCPUfloat32eagermodel withfloat64logsumexp/aggregation can differ from originalCUDAfloat32CE; no exactnumericreproductionpromise.

USC officialdownload failed HTTPSexpiredcertificate (notbypassed). Secure pinnedthirdpartymirror0d59e0efc834004be53ba7569a7793ea8fb13741 contains500dev/500test withlabels. Sourcecorrespondence to officialarchiveunverified; no explicitlicensegrant found, fullrawprivate. Firstownpreparationscript periodassumption failedondev210trailingwhitespace, correctedbeforeinference to exactoriginalp[:-1] semantics; firstfailurepreserved.

Proposedextension: unlabeled-dev-scaled reciprocalagreementreviewranking vsforwardmargin atfixed50%testcoverage, matchedsameforwardpredictions; strongreverse/LMmarginselectorsretained. No claimnewPMI ornewcausalmodel. Nooutcomesknownbeforeprotocolfreeze.
