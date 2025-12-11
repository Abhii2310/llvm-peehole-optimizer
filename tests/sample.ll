; sample IR for demo (simple and small)
define i32 @mul_example(i32 %x) {
entry:
  %mul = mul i32 %x, 8
  %add0 = add i32 %mul, 0
  %fold = add i32 3, 4
  ret i32 %add0
}

