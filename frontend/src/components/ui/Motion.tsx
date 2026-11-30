import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '@/utils/format';

export const EASE_ENTERPRISE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export const FadeInSection: React.FC<{
  children: React.ReactNode;
  delay?: number;
  className?: string;
}> = ({ children, delay = 0, className }) => {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : { opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, delay: reduced ? 0 : Math.min(delay, 0.1), ease: EASE_ENTERPRISE }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

export const StaggerGroup: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className }) => {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : 'hidden'}
      animate="visible"
      variants={{
        hidden: {},
        visible: {
          transition: {
            staggerChildren: reduced ? 0 : 0.03,
          },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

export const StaggerItem: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className }) => {
  const reduced = useReducedMotion();
  return (
    <motion.div
      variants={
        reduced
          ? undefined
          : {
              hidden: { opacity: 0, y: 4 },
              visible: { opacity: 1, y: 0, transition: { duration: 0.16, ease: EASE_ENTERPRISE } },
            }
      }
      className={cn(className)}
    >
      {children}
    </motion.div>
  );
};
