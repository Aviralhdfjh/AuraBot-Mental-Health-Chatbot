import React from 'react';

const CrisisModal = ({ isOpen, userContact, onClose }) => {
  if (!isOpen) return null;

  const helplines = [
    { name: "National Suicide Prevention", number: "111", info: "24/7 India" },
    { name: "State Mental Health (UP)", number: "104", info: "UP support" },
    { name: "KIRAN Helpline", number: "1800-599-0019", info: "National helpline" },
    { name: "Vandrevala Foundation", number: "9999666555", info: "24/7 support" }
  ];

  const handleBackdropClick = () => {
    if (onClose) onClose();
  };

  const stopPropagation = (e) => {
    e.stopPropagation();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      onClick={handleBackdropClick}
    >
      <div className="absolute inset-0 bg-black bg-opacity-75"></div>
      
      <div
        className="relative bg-red-600 text-white p-6 rounded-lg max-w-2xl w-full mx-4"
        onClick={stopPropagation}
      >
        {/* Close button */}
        <button
          type="button"
          onClick={onClose}
          className="absolute top-3 right-3 text-white hover:text-yellow-200 text-2xl leading-none"
          aria-label="Close crisis information"
        >
          ×
        </button>
        {/* Header */}
        <div className="text-center mb-6">
          <div className="text-5xl mb-3">🚨</div>
          <h1 className="text-3xl font-bold mb-2">CRISIS SUPPORT</h1>
          <p className="text-lg">You're not alone - help is available now</p>
        </div>

        {/* Helplines */}
        <div className="bg-red-700 p-4 rounded-lg mb-4">
          <h2 className="text-xl font-bold mb-3 text-center">Emergency Helplines</h2>
          <div className="space-y-3">
            {helplines.map((line, i) => (
              <div key={i} className="bg-red-800 p-3 rounded">
                <h3 className="font-bold">{line.name}</h3>
                <p className="text-2xl font-bold text-yellow-300 my-1">{line.number}</p>
                <p className="text-sm opacity-90">{line.info}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Personal Contact */}
        {userContact && (
          <div className="bg-red-700 p-4 rounded-lg mb-4">
            <h2 className="text-xl font-bold mb-2 text-center">Your Contact</h2>
            <div className="bg-red-800 p-3 rounded text-center">
              <p className="font-bold text-lg">{userContact.name}</p>
              <p className="text-2xl font-bold text-yellow-300 my-1">{userContact.phone}</p>
              <p className="text-sm opacity-90">{userContact.relationship}</p>
            </div>
          </div>
        )}

        {/* Quick Actions */}
        <div className="grid grid-cols-3 gap-3 mb-4">
          <div className="bg-red-800 p-3 rounded text-center">
            <div className="text-2xl mb-1">🏥</div>
            <p className="text-sm font-bold">Go to ER</p>
          </div>
          <div className="bg-red-800 p-3 rounded text-center">
            <div className="text-2xl mb-1">👥</div>
            <p className="text-sm font-bold">Call Someone</p>
          </div>
          <div className="bg-red-800 p-3 rounded text-center">
            <div className="text-2xl mb-1">🧘</div>
            <p className="text-sm font-bold">Stay Safe</p>
          </div>
        </div>

        {/* Reminders */}
        <div className="bg-red-800 p-4 rounded-lg mb-4">
          <p className="text-center font-bold">Remember:</p>
          <ul className="mt-2 space-y-1 text-sm">
            <li>• You are not alone - help is available 24/7</li>
            <li>• This feeling is temporary and will pass</li>
            <li>• Reaching out is a sign of strength</li>
          </ul>
        </div>

        {/* Footer */}
        <div className="flex flex-col items-center space-y-3 mt-2">
          <p className="text-center text-yellow-300 font-bold">
            Please reach out for help right now
          </p>
          <button
            type="button"
            onClick={onClose}
            className="mt-1 px-4 py-2 bg-white text-red-700 font-semibold rounded hover:bg-gray-100 transition-colors"
          >
            I understand
          </button>
        </div>
      </div>
    </div>
  );
};

export default CrisisModal;