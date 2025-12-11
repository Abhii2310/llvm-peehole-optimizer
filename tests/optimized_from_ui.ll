; sample IR for demo (simple and small)
define i32 @mul_example(i32 %x) {
entry:
%mul = shl i32 %x, 3
%add0 = %mul
%fold = 7
  ret i32 %add0
}

