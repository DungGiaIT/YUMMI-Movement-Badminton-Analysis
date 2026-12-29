import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import type { ComponentProps } from "react";

const variants = cva(
  "inline-flex items-center justify-center gap-2 action px-5 py-3 text-sm font-extrabold cursor-pointer transition disabled:opacity-50 disabled:cursor-wait focus-visible:ring-4 [&_svg]:size-4",
  {
    variants: {
      variant: {
        default: "bg-[#102443] text-white hover:bg-[#214275]",
        accent: "bg-[#cefa32] text-[#0b1b35] hover:bg-[#e1ff72]",
        outline: "bg-white border border-[#dae3df] hover:bg-[#eff5ed]",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  asChild,
  variant,
  className,
  ...props
}: ComponentProps<"button"> &
  VariantProps<typeof variants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : "button";
  return <Comp className={cn(variants({ variant }), className)} {...props} />;
}
