import React from 'react';


const InteractiveElements = ({ elements, onElementClick, isDisabled = false }) => {
  if (!elements || elements.length === 0) {
    return null;
  }

  const handleClick = (element) => {
    if (isDisabled) return;
    onElementClick(element);
  };

  return (
    <div className="mt-4 space-y-2">
      <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
        Choose an option to continue:
      </p>
      
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {elements.map((element, index) => (
          <button
            key={index}
            onClick={() => handleClick(element)}
            disabled={isDisabled}
            className={`
              group relative px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200
              border-2 text-left
              ${isDisabled 
                ? 'bg-gray-100 dark:bg-gray-800 text-gray-400 dark:text-gray-600 border-gray-200 dark:border-gray-700 cursor-not-allowed' 
                : 'bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border-gray-200 dark:border-gray-600 hover:border-primary hover:bg-primary/5 dark:hover:bg-primary/10 hover:scale-[1.02] hover:shadow-md cursor-pointer'
              }
            `}
          >
            {/* Button content */}
            <div className="flex items-center space-x-2">
              <span className="text-base">{element.text.split(' ')[0]}</span>
              <span className="flex-1">{element.text.substring(element.text.indexOf(' ') + 1)}</span>
            </div>
            
            {/* Hover indicator */}
            {!isDisabled && (
              <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-primary/0 to-primary/5 opacity-0 group-hover:opacity-100 transition-opacity duration-200" />
            )}
            
            {/* Click ripple effect */}
            {!isDisabled && (
              <div className="absolute inset-0 rounded-xl overflow-hidden">
                <div className="absolute inset-0 bg-primary/10 scale-0 group-active:scale-100 transition-transform duration-150 origin-center rounded-xl" />
              </div>
            )}
          </button>
        ))}
      </div>
      
      {/* Helper text */}
      <p className="text-xs text-gray-400 dark:text-gray-500 mt-3 italic">
        💡 These options are personalized based on what you've shared
      </p>
    </div>
  );
};

export default InteractiveElements;
